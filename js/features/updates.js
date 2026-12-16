/* Стартовый баннер обновлений. */

function updSeenKey() {
    const u = UPDATES[0];
    return u ? u.v + "|" + (u.title || "") : "";
}
function showUpd(force) {
    const u = UPDATES[0];
    if (!u) return;
    let seen = null;
    try {
        seen = localStorage.getItem("mcw_upd");
    } catch (e) {}
    if (!force && seen === updSeenKey()) return;
    $("uv").textContent = "ОБНОВЛЕНИЕ " + u.v;
    $("ud").textContent = u.date || "";
    $("ut").textContent = u.title;
    const ic = $("ui");
    ic.innerHTML = "";
    (u.icons || []).forEach((id) => {
        const it = byAny(id);
        if (it) {
            const im = document.createElement("img");
            im.src = it.img;
            im.alt = it.n;
            im.title = it.n;
            ic.appendChild(im);
        }
    });
    const ul = $("ul");
    ul.innerHTML = "";
    u.items.forEach(([t, s]) => {
        const li = document.createElement("li"),
            g = document.createElement("span");
        g.className = "tag " + t;
        g.textContent = t === "new" ? "НОВОЕ" : t === "fix" ? "ИСПРАВЛЕНО" : "ИЗМЕНЕНО";
        li.append(g, document.createTextNode(s));
        ul.appendChild(li);
    });
    $("upd").classList.add("on");
    $("upd").scrollTop = 0;
    window.dispatchEvent(new CustomEvent("mcw:update-open"));
}
function hideUpd() {
    $("upd").classList.remove("on");
    try {
        localStorage.setItem("mcw_upd", updSeenKey());
    } catch (e) {}
    if (typeof markUpdateRead === "function") markUpdateRead(UPDATES[0].v);
    window.dispatchEvent(new CustomEvent("mcw:update-seen"));
    checkGameOver();
}
$("up").onclick = hideUpd;
$("upd").addEventListener("click", (e) => {
    if (e.target === $("upd")) hideUpd();
});
