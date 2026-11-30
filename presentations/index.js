"use strict";
(async () => {
  const list = document.getElementById("entries");
  const make = (tag, text, cls) => {
    const node = document.createElement(tag);
    if (text) node.textContent = text;
    if (cls) node.className = cls;
    return node;
  };
  async function render(item) {
    const row = make("li");
    const date = make("time", item.date, "meta");
    date.dateTime = item.date;
    row.append(date);
    const title = make("p", "", "label");
    let ready = false;
    // A missing manifest means the deck has not yet been uploaded.
    try {
      const r = await fetch(item.folder + "/manifest.json", {cache:"no-cache"});
      if (r.ok) {
        const m = await r.json();
        ready = m.version === 1 && m.entry === "index.html" &&
                m.date === item.date && m.title === item.title;
      }
    } catch {}
    if (ready) {
      const a = make("a", item.title);
      a.href = item.folder + "/index.html";
      title.append(a);
    } else {
      title.textContent = item.title;
      title.append(make("span", "（準備中）", "meta"));
    }
    row.append(title);
    if (item.description) row.append(make("p", item.description, "meta"));
    return row;
  }
  try {
    const response = await fetch("catalog.json", {cache:"no-cache"});
    if (!response.ok) throw new Error("catalog "+response.status);
    const data = await response.json();
    if (data.version !== 1 || !Array.isArray(data.items)) throw new Error("catalog schema");
    const items = data.items.filter(i => typeof i.title === "string" &&
      /^\d{4}-\d{2}-\d{2}$/.test(i.date) &&
      /^\d{4}-\d{2}-\d{2}-[a-z0-9]+(?:-[a-z0-9]+)*$/.test(i.folder));
    items.sort((a,b) => b.date.localeCompare(a.date) || a.title.localeCompare(b.title, "ja"));
    const rows = await Promise.all(items.map(render));
    list.replaceChildren(...(rows.length ? rows : [make("li", "発表資料はまだありません。")]));
  } catch (e) {
    list.replaceChildren(make("li", "一覧を読み込めませんでした。再読み込みしてください。"));
    console.error(e);
  } finally {
    list.setAttribute("aria-busy", "false");
  }
})();
