/* Читы: доступны только в творческом режиме. */

let ownerOn = false;
let admFilled = false;

function admMsg(t, bad) {
    const e = $("admMsg");
    if (!e) return;
    e.textContent = t || "";
    e.className = "adm-msg" + (bad ? " bad" : "");
}

function admRefresh() {
    const coinsEl = $("admCoins");
    if (coinsEl) coinsEl.textContent = coinInf ? "∞" : money(coins);
    const slotsEl = $("admSlots");
    if (slotsEl) slotsEl.textContent = slotsOf(inv) + " / " + SL;
    const chestEl = $("admChest");
    if (chestEl) chestEl.textContent = slotsOf(chest) + " / " + chestSL;
    const inf = $("admCoinInf");
    if (inf) {
        inf.textContent = coinInf ? "∞ включены" : "∞ монеты";
        inf.setAttribute("aria-pressed", coinInf ? "true" : "false");
        inf.classList.toggle("on", coinInf);
    }
    const auto = $("admAuto");
    if (auto) {
        auto.textContent = autoOwned ? "Автокликер: вкл" : "Автокликер";
        auto.setAttribute("aria-pressed", autoOwned ? "true" : "false");
        auto.classList.toggle("on", autoOwned);
    }
    const luck = $("admLuck");
    if (luck) luck.textContent = "Удача: " + clkLuck + "%";
}

function admDone(msg, bad) {
    render();
    admRefresh();
    admMsg(msg, bad);
}

function ownerTab() {
    const mode = typeof GAME_MODE === "undefined" ? "" : GAME_MODE;
    const show = mode === "creative";
    ownerOn = show;
    const b = $("t9"),
        l = $("mnuadmline");
    if (b) {
        b.hidden = !show;
        if (!show) b.classList.remove("on");
    }
    if (l) l.hidden = !show;
    if (!show) ownerClose();
}

function ownerOpen() {
    if (typeof GAME_MODE !== "undefined" && GAME_MODE !== "creative") return;
    const adm = $("adm");
    if (!adm) return;
    ownerTab();
    if (!admFilled) admFill();
    adm.classList.add("on");
    $("admBody").hidden = false;
    $("admBody").removeAttribute("inert");
    admRefresh();
    admMsg("");
    setTimeout(() => {
        const x = $("admClose");
        if (x && adm.classList.contains("on")) x.focus();
    }, 40);
}

function ownerClose() {
    const adm = $("adm");
    if (adm) adm.classList.remove("on");
    admMsg("");
    if (typeof checkGameOver === "function") checkGameOver();
}

function admFill() {
    admFilled = true;
    const sel = $("admItemPick");
    if (!sel) return;
    sel.innerHTML = "";
    ITEMS.forEach((it) => {
        const o = document.createElement("option");
        o.value = it.id;
        o.textContent = it.n;
        sel.appendChild(o);
    });
    sel.value = "dia";
}

function admAddItem(id, n) {
    const it = by(id);
    if (!it) return 0;
    const can = Math.min(Math.max(0, Math.floor(n) || 0), room(id));
    if (can < 1) return 0;
    inv[id] = (inv[id] || 0) + can;
    got[id] = 1;
    return can;
}

function admCoinsAdd() {
    const n = Math.max(1, Math.floor(+$("admCoinAmount").value) || 1);
    coins += n;
    admDone("Начислено " + money(n) + " " + coinsWord(n) + ".");
}

function admCoinsZero() {
    coins = 0;
    coinInf = false;
    admDone("Монеты обнулены.");
}

function admCoinsInf() {
    coinInf = !coinInf;
    admDone(coinInf ? "Бесконечные монеты включены." : "Бесконечные монеты выключены.");
}

function admItemGive() {
    const id = $("admItemPick").value;
    const n = Math.max(1, Math.floor(+$("admItemCount").value) || 1);
    const gotN = admAddItem(id, n);
    if (!gotN) {
        admMsg(NO_ROOM, true);
        return;
    }
    admDone("Выдано: " + by(id).n + " ×" + gotN + ".");
}

function admItemFill() {
    const id = $("admItemPick").value;
    const gotN = admAddItem(id, room(id));
    if (!gotN) {
        admMsg(NO_ROOM, true);
        return;
    }
    admDone("Заполнено: " + by(id).n + " ×" + gotN + ".");
}

function admItemAll() {
    let n = 0;
    for (const it of ITEMS) {
        if (room(it.id) < 1) continue;
        inv[it.id] = (inv[it.id] || 0) + 1;
        got[it.id] = 1;
        n++;
    }
    if (!n) {
        admMsg(NO_ROOM, true);
        return;
    }
    admDone("Выдано предметов: " + n + ".");
}

function admChestSlots() {
    if (chestSL >= MAXC) {
        admMsg("Сундук уже максимального размера.", true);
        return;
    }
    chestSL = Math.min(MAXC, chestSL + 10);
    admDone("Слотов в сундуке: " + chestSL + ".");
}

function admAuto() {
    autoOwned = !autoOwned;
    autoPaused = false;
    admDone(autoOwned ? "Автокликер включён." : "Автокликер выключен.");
}

function admLuck() {
    clkLuck = clkLuck >= 100 ? 0 : Math.min(100, clkLuck + 25);
    admDone("Удача кликера: " + clkLuck + "%.");
}

function admClearInv() {
    if (!confirm("Очистить инвентарь?")) return;
    inv = {};
    bet = null;
    betK = -1;
    tgt = null;
    admDone("Инвентарь очищен.");
}

function admClearChest() {
    if (!confirm("Очистить сундук?")) return;
    chest = {};
    admDone("Сундук очищен.");
}

function admReset() {
    if (!confirm("Сбросить весь прогресс?")) return;
    resetGameState();
    setTab("roulette");
    admRefresh();
    admMsg("Прогресс сброшен.");
}

function ownerInit() {
    $("admClose").onclick = ownerClose;
    const bind = (id, fn) => {
        const e = $(id);
        if (e) e.onclick = fn;
    };
    bind("admCoinAdd", admCoinsAdd);
    bind("admCoinZero", admCoinsZero);
    bind("admCoinInf", admCoinsInf);
    bind("admItemGive", admItemGive);
    bind("admItemFill", admItemFill);
    bind("admItemAll", admItemAll);
    bind("admChestSlots", admChestSlots);
    bind("admAuto", admAuto);
    bind("admLuck", admLuck);
    bind("admClearInv", admClearInv);
    bind("admClearChest", admClearChest);
    bind("admReset", admReset);
    $("t9").onclick = () => {
        closeMenu();
        ownerOpen();
    };
    const ttl = $("ttl");
    let hold = 0;
    const stop = () => {
        clearTimeout(hold);
        hold = 0;
    };
    ttl.addEventListener("pointerdown", (e) => {
        if (e.pointerType === "mouse" && e.button !== 0) return;
        stop();
        hold = setTimeout(() => {
            hold = 0;
            ownerOpen();
        }, 1400);
    });
    ["pointerup", "pointercancel", "pointerleave"].forEach((n) => ttl.addEventListener(n, stop));
    window.addEventListener("pointerup", stop);
    ttl.addEventListener("contextmenu", (e) => e.preventDefault());
    document.addEventListener("keydown", (e) => {
        if (e.key === "Escape" && $("adm").classList.contains("on")) ownerClose();
    });
    if (new URLSearchParams(location.search).has("admin")) {
        try {
            history.replaceState(null, "", location.pathname + location.hash);
        } catch (e) {}
        ownerOpen();
    } else {
        ownerTab();
    }
}
