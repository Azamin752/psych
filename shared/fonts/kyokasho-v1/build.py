#!/usr/bin/env python3
"""Build Psych Kyokasho v1 from OFL Klee One. Run using system Python with FontForge, fontTools and Brotli."""
from pathlib import Path
import subprocess
import tempfile
import hashlib
import urllib.request
import fontforge
from fontTools.ttLib import TTFont

HERE = Path(__file__).resolve().parent
UPSTREAM = "8b0532731b63ad8a445ca341d8d7d941079b83ab"
ROOT = "https://raw.githubusercontent.com/fontworks-fonts/Klee/" + UPSTREAM + "/"
SOURCES = {
    "Regular.ttf": ("fonts/ttf/KleeOne-Regular.ttf", "a8d1fb83ab703597032b50ace882488916150692"),
    "SemiBold.ttf": ("fonts/ttf/KleeOne-SemiBold.ttf", "33a9341b2890907cef703cf055533809d5d2f037"),
    "OFL.txt": ("OFL.txt", "cb9ced3f0aad10958824080d84c391100bc53986"),
}
FAMILY = "Psych Kyokasho"
STYLES = {400:"Regular",600:"SemiBold",700:"Bold",800:"ExtraBold"}

def download(dest, spec):
    path, expected = spec
    req = urllib.request.Request(ROOT + path, headers={"User-Agent":"Psych-font-build"})
    with urllib.request.urlopen(req, timeout=90) as response:
        data = response.read()
    blob = hashlib.sha1(("blob %d\\0" % len(data)).replace("\\0", "\0").encode() + data).hexdigest()
    if blob != expected:
        raise ValueError(f"Upstream Git hash mismatch: {path}: {blob}")
    dest.write_bytes(data)

def embolden(src, dest, ratio):
    ff = fontforge.open(str(src))
    # Preserve advances. Retain counters where possible to avoid crushing dense kanji.
    widths = {g.glyphname: g.width for g in ff.glyphs()}
    ff.selection.all()
    ff.changeWeight(round(ff.em * ratio), "auto", 0, 0, "retain")
    for g in ff.glyphs():
        if g.glyphname in widths:
            g.width = widths[g.glyphname]
    ff.generate(str(dest))
    ff.close()

def emit(source, original, weight):
    font = TTFont(source)
    ref = TTFont(original)
    cmap, before = font.getBestCmap(), ref.getBestCmap()
    if set(cmap) != set(before):
        missing = sorted(set(before)-set(cmap))
        extra = sorted(set(cmap)-set(before))
        raise ValueError(f"Character coverage changed: missing {len(missing)}, extra {len(extra)}")
    if font["head"].unitsPerEm != ref["head"].unitsPerEm:
        raise ValueError("Units per em changed")
    # Restore horizontal advances, keeping new outline side bearings.
    for cp, oldname in before.items():
        name = cmap[cp]
        oldadvance = ref["hmtx"][oldname][0]
        _, bearing = font["hmtx"][name]
        font["hmtx"][name] = (oldadvance, bearing)
    style = STYLES[weight]
    legacy = FAMILY if weight in (400,700) else FAMILY+" "+style
    legacy_style = "Bold" if weight == 700 else "Regular"
    names = font["name"]
    # Preserve original copyright, author and license metadata.
    for n in ref["name"].names:
        if n.nameID in (0,8,9,13,14):
            try:
                names.setName(n.toUnicode(),n.nameID,n.platformID,n.platEncID,n.langID)
            except UnicodeError:
                pass
    rename = {1:legacy,2:legacy_style,3:FAMILY+" "+style+" v1",4:FAMILY+" "+style,5:"Version 1.000",6:"PsychKyokasho-"+style,16:FAMILY,17:style,21:legacy,22:legacy_style}
    for record in list(names.names):
        if record.nameID in rename:
            names.removeNames(nameID=record.nameID,platformID=record.platformID,platEncID=record.platEncID,langID=record.langID)
    for nid, value in rename.items():
        names.setName(value,nid,3,1,0x409)
        names.setName(value,nid,1,0,0)
    os2=font["OS/2"]
    os2.usWeightClass=weight
    os2.fsSelection &= ~((1<<0)|(1<<5)|(1<<6))
    os2.fsSelection |= (1<<5) if weight==700 else (1<<6)
    font["head"].macStyle &= ~3
    if weight==700:
        font["head"].macStyle |= 1
    if "DSIG" in font:
        del font["DSIG"]
    font.flavor="woff2"
    out=HERE/(style+".woff2")
    font.save(out)
    check=TTFont(out)
    assert check["OS/2"].usWeightClass == weight
    assert set(check.getBestCmap()) == set(before)
    for cp,name in check.getBestCmap().items():
        assert check["hmtx"][name][0] == ref["hmtx"][before[cp]][0], hex(cp)
    print(out.name, out.stat().st_size, "bytes,",len(before),"characters", flush=True)
    check.close()
    font.close()
    ref.close()

def main():
    with tempfile.TemporaryDirectory() as tmp:
        tmp=Path(tmp)
        for name,spec in SOURCES.items():
            download(tmp/name,spec)
        (HERE/"LICENSE.txt").write_bytes((tmp/"OFL.txt").read_bytes())
        emit(tmp/"Regular.ttf",tmp/"Regular.ttf",400)
        emit(tmp/"SemiBold.ttf",tmp/"SemiBold.ttf",600)
        for weight,ratio in [(700,.026),(800,.044)]:
            dest=tmp/(STYLES[weight]+".ttf")
            embolden(tmp/"SemiBold.ttf",dest,ratio)
            emit(dest,tmp/"SemiBold.ttf",weight)
    print("Build completed. Visual inspection is still required.",flush=True)

if __name__=="__main__":
    main()
