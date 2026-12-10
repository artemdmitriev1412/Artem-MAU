/* Достижения: первое получение предмета в любом разделе игры. */

function toastGot(id) {
    const it = by(id);
    if (!it) return;
    const icon = $("ti"),
        name = $("tn"),
        box = $("toast");
    if (icon) icon.src = it.img;
    if (name) name.textContent = it.n;
    if (!box) return;
    clearTimeout(toastGot.timer);
    box.classList.remove("on");
    void box.offsetWidth;
    box.classList.add("on");
    toastGot.timer = setTimeout(() => box.classList.remove("on"), 3200);
}

/* Возвращает true, если предмет получен впервые. silent — без всплывашки. */
function markGot(id, silent) {
    if (!id || !by(id) || got[id]) return false;
    got[id] = 1;
    if (!silent) toastGot(id);
    return true;
}
