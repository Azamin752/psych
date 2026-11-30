#!/usr/bin/env python3
"""Register a converted, self-contained HTML deck. Does not commit or push."""
import argparse
import datetime
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import shutil
import tempfile
import zipfile
from html.parser import HTMLParser
from urllib.parse import urlsplit, unquote

ROOT = Path(__file__).resolve().parents[1]
ALLOWED = {".html", ".css", ".js", ".mjs", ".json", ".txt", ".md", ".png", ".jpg", ".jpeg", ".webp", ".gif", ".svg", ".mp4", ".webm", ".wav", ".mp3"}

class References(HTMLParser):
    def __init__(self):
        super().__init__()
        self.paths = []
    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag in {"script", "img", "source", "video", "audio", "iframe"} and a.get("src"):
            self.paths.append(a["src"])
        if tag == "link" and a.get("href"):
            self.paths.append(a["href"])
        if tag == "video" and a.get("poster"):
            self.paths.append(a["poster"])

def safe_extract(source, work):
    if source.is_dir():
        return source
    with zipfile.ZipFile(source) as z:
        for item in z.infolist():
            p = PurePosixPath(item.filename)
            if p.is_absolute() or ".." in p.parts or "\\" in item.filename or ":" in item.filename:
                raise ValueError("unsafe ZIP path: " + item.filename)
            if (item.external_attr >> 16) & 0o170000 == 0o120000:
                raise ValueError("symlinks are not supported")
            if item.file_size >= 100 * 1024 * 1024:
                raise ValueError("file exceeds GitHub limit: " + item.filename)
        z.extractall(work)
    if (work / "index.html").is_file():
        return work
    entries = list(work.rglob("index.html"))
    if len(entries) != 1:
        raise ValueError("ZIP needs a single identifiable presentation index.html")
    return entries[0].parent

def validate_ref(root, parent, ref):
    if not ref or ref.startswith("#"):
        return
    url = urlsplit(ref)
    if url.scheme or url.netloc:
        if url.scheme == "file":
            raise ValueError("file URL is not portable: " + ref)
        return
    if not url.path:
        return
    if url.path.startswith("/"):
        raise ValueError("use relative paths: " + ref)
    target = (parent / unquote(url.path)).resolve()
    if not target.is_relative_to(root.resolve()):
        raise ValueError("reference leaves the deck: " + ref)
    if not target.is_file():
        raise ValueError("missing asset: " + ref)

def pack(source, dest):
    files = []
    for path in sorted(source.rglob("*")):
        if path.is_symlink():
            raise ValueError("symlinks are not supported: " + str(path))
        if not path.is_file():
            continue
        rel = path.relative_to(source)
        if any(p.startswith(".") or p == "__MACOSX" for p in rel.parts):
            continue
        if rel.as_posix() == "manifest.json":
            continue
        if path.suffix.lower() not in ALLOWED:
            raise ValueError("unsupported public asset: " + rel.as_posix())
        size = path.stat().st_size
        if size >= 100 * 1024 * 1024:
            raise ValueError("file exceeds GitHub limit: " + rel.as_posix())
        if size >= 25 * 1024 * 1024:
            print("Warning: use git instead of browser upload for", rel)
        out = dest / rel
        out.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, out)
        files.append({"path":rel.as_posix(),"bytes":size,"sha256":hashlib.sha256(out.read_bytes()).hexdigest()})
    entry = dest / "index.html"
    if not entry.is_file():
        raise ValueError("index.html is required")
    for html_file in dest.rglob("*.html"):
        parser = References()
        parser.feed(html_file.read_text(encoding="utf-8"))
        for ref in parser.paths:
            validate_ref(dest, html_file.parent, ref)
    html = entry.read_text(encoding="utf-8")
    match = re.search(r"const\s+slides\s*=\s*", html)
    count = None
    if match:
        try:
            slides, _ = json.JSONDecoder().raw_decode(html[match.end():])
        except json.JSONDecodeError:
            print("Note: slides are not JSON; check dynamic references in browser.")
        else:
            if isinstance(slides, list):
                count = len(slides)
                for slide in slides:
                    if not isinstance(slide, dict):
                        continue
                    validate_ref(dest, dest, slide.get("image"))
                    for item in slide.get("items", []):
                        if item.get("kind") == "video":
                            validate_ref(dest, dest, item.get("path"))
    return files, count

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--source", type=Path, required=True)
    p.add_argument("--date", required=True)
    p.add_argument("--slug", required=True)
    p.add_argument("--title", required=True)
    p.add_argument("--description", default="")
    p.add_argument("--root", type=Path, default=ROOT, help="presentations directory")
    a = p.parse_args()
    if datetime.date.fromisoformat(a.date).isoformat() != a.date:
        p.error("date must be YYYY-MM-DD")
    if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", a.slug):
        p.error("slug must be lowercase ASCII with hyphens")
    root = a.root.resolve()
    folder = a.date + "-" + a.slug
    dest = root / folder
    if dest.exists():
        p.error("destination already exists; existing presentations are not overwritten")
    catalog_path = root / "catalog.json"
    catalog = json.loads(catalog_path.read_text(encoding="utf-8"))
    if catalog.get("version") != 1 or not isinstance(catalog.get("items"), list):
        raise ValueError("unsupported catalog schema")
    item = {"title":a.title,"date":a.date,"folder":folder,"description":a.description}
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        source = safe_extract(a.source.resolve(), work / "source")
        stage = work / "deck"
        stage.mkdir()
        files, count = pack(source, stage)
        manifest = {"version":1,"entry":"index.html","title":a.title,"date":a.date,
                    "slideCount":count,"files":files}
        (stage / "manifest.json").write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+"\n", encoding="utf-8")
        catalog["items"] = [i for i in catalog["items"] if i["folder"] != folder] + [item]
        shutil.copytree(stage, dest)
    catalog_path.write_text(json.dumps(catalog,ensure_ascii=False,indent=2)+"\n", encoding="utf-8")
    print("Prepared", dest, "|", len(files), "files |", count, "slides")
    print("Review public content, dynamic references and playback before committing.")

if __name__ == "__main__":
    main()
