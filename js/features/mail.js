/* Почта: обновления и подарки. */

const MAIL_STATE_KEY = "mcw_mail";
const MAIL_KEEP_MS = 3 * 24 * 60 * 60 * 1000;
let mailCache = null,
    mailFlash = "",
    mailFlashBad = false;

function mailUpdateKey(u) {
    return "u:" + (u && u.v != null ? u.v : "");
}
function mailGiftKey(g) {
    return "g:" + (g && g.id != null ? g.id : "");
}
function mailUpdateList() {
    // В почте по умолчанию показываем только последнее обновление,
    // а не всю старую историю версий.
    return (Array.isArray(UPDATES) ? UPDATES : []).slice(0, 1).map((u, i) => ({
        id: mailUpdateKey(u) || "u:" + i,
        type: "update",
        v: u.v || "",
        date: u.date || "",
        title: u.title || "",
        icons: Array.isArray(u.icons) ? u.icons : [],
        rows: Array.isArray(u.items) ? u.items : [],
    }));
}
function mailGiftList() {
    const raw = typeof GIFTS !== "undefined" && Array.isArray(GIFTS) ? GIFTS : [];
    return raw.map((g, i) => {
        const gift = g && typeof g === "object" ? g : {};
        const rewards = gift.items && typeof gift.items === "object" ? gift.items : {};
        return {
            id: mailGiftKey(gift) || "g:" + i,
            type: "gift",
            date: gift.date || "",
            title: gift.title || "Подарок",
            text: gift.text || "",
            icons: Array.isArray(gift.icons) ? gift.icons : Object.keys(rewards),
            rewards,
            coins: Math.max(0, Math.floor(+gift.coins || 0)),
        };
    });
}
function mailAllItems() {
    return [...mailGiftList(), ...mailUpdateList()];
}
function mailState() {
    if (mailCache) return mailCache;
    let st = null;
    try {
        st = JSON.parse(gameStorage.getItem(MAIL_STATE_KEY) || "null");
    } catch (e) {}
    if (!st || typeof st !== "object") st = {};
    const norm = (v) => (Array.isArray(v) ? [...new Set(v.filter((x) => typeof x === "string"))] : []);
    const fresh = !Array.isArray(st.read) && !Array.isArray(st.cleared) && !Array.isArray(st.claimed);
    st = {
        read: norm(st.read),
        cleared: norm(st.cleared),
        claimed: norm(st.claimed),
    };
    if (fresh) {
        // Старые обновления не считаем новыми: непрочитанным остаётся только последнее.
        const updates = mailUpdateList();
        st.read = updates.slice(1).map((u) => u.id);
        try {
            const seen = gameStorage.getItem("mcw_upd") || "";
            if (updates[0] && seen.split("|")[0] === updates[0].v) {
                st.read.push(updates[0].id);
            }
        } catch (e) {}
    }
    mailCache = st;
    return st;
}
function saveMailState() {
    if (!mailCache) return;
    try {
        gameStorage.setItem(MAIL_STATE_KEY, JSON.stringify(mailCache));
    } catch (e) {}
}
const MAIL_MONTHS = {
    "января": 0, "февраля": 1, "марта": 2, "апреля": 3,
    "мая": 4, "июня": 5, "июля": 6, "августа": 7,
    "сентября": 8, "октября": 9, "ноября": 10, "декабря": 11,
};
function mailDateAt(s) {
    if (!s) return 0;
    const text = String(s).trim();
    const ru = text.match(/^(\d{1,2})\s+([а-яё]+)\s+(\d{4})$/i);
    if (ru) {
        const month = MAIL_MONTHS[ru[2].toLowerCase()];
        if (month != null) {
            const d = new Date(+ru[3], month, +ru[1]);
            if (d.getFullYear() === +ru[3] && d.getMonth() === month && d.getDate() === +ru[1]) {
                return d.getTime();
            }
        }
    }
    const parsed = Date.parse(text);
    return Number.isNaN(parsed) ? 0 : parsed;
}
function mailGiftExpired(m) {
    // Подарок живёт в почте 3 дня с даты выхода, потом удаляется.
    const releasedAt = mailDateAt(m.date);
    return !!releasedAt && Date.now() >= releasedAt + MAIL_KEEP_MS;
}
function mailGiftDaysLeft(m) {
    const releasedAt = mailDateAt(m.date);
    if (!releasedAt) return 0;
    const left = releasedAt + MAIL_KEEP_MS - Date.now();
    return left > 0 ? Math.ceil(left / (24 * 60 * 60 * 1000)) : 0;
}
function mailGiftLeftText(m) {
    const n = mailGiftDaysLeft(m);
    if (!n) return "";
    const mod10 = n % 10,
        mod100 = n % 100;
    if (mod10 === 1 && mod100 !== 11) return "Остался 1 день";
    if (mod10 >= 2 && mod10 <= 4 && (mod100 < 12 || mod100 > 14)) return "Осталось " + n + " дня";
    return "Осталось " + n + " дней";
}
function mailVisibleItems() {
    const st = mailState();
    return mailAllItems().filter((m) => {
        if (st.cleared.includes(m.id)) return false;
        // Полученный подарок исчезает из почты сразу.
        if (m.type === "gift" && st.claimed.includes(m.id)) return false;
        if (m.type === "gift" && mailGiftExpired(m)) return false;
        return true;
    });
}
function mailUnreadCount() {
    const st = mailState();
    return mailVisibleItems().filter(
        (m) => !st.read.includes(m.id) || (m.type === "gift" && !st.claimed.includes(m.id))
    ).length;
}
function markUpdateRead(v) {
    const id = "u:" + v;
    const st = mailState();
    if (st.cleared.includes(id)) return;
    if (!st.read.includes(id)) st.read.push(id);
    saveMailState();
    renderMailButton();
}
function mailNote(t, cls) {
    const e = $("mailNote");
    if (!e) return;
    e.textContent = t || "";
    e.className = "mail-note" + (t ? " " + (cls || "good") : "");
}
function renderMailButton() {
    const btn = $("mailOpen");
    if (!btn) return;
    const n = mailUnreadCount();
    const badge = $("mailBadge");
    if (badge) {
        badge.hidden = n < 1;
        badge.textContent = n > 99 ? "99+" : String(n);
    }
    btn.classList.toggle("has-mail", n > 0);
    btn.setAttribute("aria-label", n ? "Почта, новых сообщений: " + n : "Почта");
    btn.title = n ? "Почта (" + n + ")" : "Почта";
}
function mailExtraSlots(items) {
    let extra = 0;
    for (const id in items) {
        const n = Math.max(0, Math.floor(+items[id] || 0));
        if (!n || !by(id)) continue;
        const s = stk(id);
        const part = (inv[id] || 0) % s;
        const free = part ? s - part : 0;
        extra += Math.ceil(Math.max(0, n - free) / s);
    }
    return extra;
}
function mailTagText(type) {
    return type === "new" ? "НОВОЕ" : type === "fix" ? "ИСПРАВЛЕНО" : "ИЗМЕНЕНО";
}
function mailSection(title, items) {
    const wrap = document.createElement("section");
    wrap.className = "mail-section";
    const h = document.createElement("h3");
    h.textContent = title;
    wrap.appendChild(h);
    items.forEach((m) => {
        wrap.appendChild(m.type === "gift" ? mailGiftCard(m) : mailUpdateCard(m));
    });
    return wrap;
}
function mailGiftCard(m) {
    const st = mailState();
    const claimed = st.claimed.includes(m.id);
    const card = document.createElement("article");
    card.className = "mail-card gift " + (claimed ? "claimed" : "unclaimed");
    const top = document.createElement("div");
    top.className = "mc-top";
    const kind = document.createElement("span");
    kind.className = "mc-kind gift";
    kind.textContent = "ПОДАРОК";
    top.appendChild(kind);
    if (m.date) {
        const d = document.createElement("span");
        d.className = "mc-date";
        d.textContent = m.date;
        top.appendChild(d);
    }
    if (!claimed) {
        const left = mailGiftLeftText(m);
        if (left) {
            const l = document.createElement("span");
            l.className = "mc-left";
            l.textContent = left;
            top.appendChild(l);
        }
    }
    const t = document.createElement("div");
    t.className = "mc-title";
    t.textContent = m.title;
    card.append(top, t);
    if (m.text) {
        const p = document.createElement("p");
        p.className = "mc-text";
        p.textContent = m.text;
        card.appendChild(p);
    }
    const rewards = document.createElement("div");
    rewards.className = "mc-rewards";
    if (m.coins > 0) {
        const r = document.createElement("span");
        r.className = "mc-reward coin";
        r.title = "Монеты";
        const im = document.createElement("img");
        im.src = coinImg;
        im.alt = "";
        const b = document.createElement("b");
        b.textContent = money(m.coins);
        r.append(im, b);
        rewards.appendChild(r);
    }
    for (const id in m.rewards) {
        const n = Math.max(0, Math.floor(+m.rewards[id] || 0));
        const it = by(id);
        if (!it || !n) continue;
        const r = document.createElement("span");
        r.className = "mc-reward";
        r.title = it.n;
        const im = document.createElement("img");
        im.src = it.img;
        im.alt = it.n;
        const b = document.createElement("b");
        b.textContent = "×" + n;
        r.append(im, b);
        rewards.appendChild(r);
    }
    if (rewards.children.length) card.appendChild(rewards);
    const act = document.createElement("div");
    act.className = "mc-act";
    if (claimed) {
        const s = document.createElement("span");
        s.className = "mc-claimed";
        s.textContent = "✓ Получено";
        act.appendChild(s);
    } else {
        const b = document.createElement("button");
        b.type = "button";
        b.className = "btn sm mc-claim";
        b.dataset.claim = m.id;
        b.textContent = "Забрать";
        b.onclick = () => claimGift(m.id);
        act.appendChild(b);
    }
    card.appendChild(act);
    return card;
}
function mailUpdateCard(m) {
    const card = document.createElement("article");
    card.className = "mail-card upd";
    const top = document.createElement("div");
    top.className = "mc-top";
    const kind = document.createElement("span");
    kind.className = "mc-kind upd";
    kind.textContent = "ОБНОВЛЕНИЕ";
    top.appendChild(kind);
    if (m.v) {
        const v = document.createElement("span");
        v.className = "uver";
        v.textContent = m.v;
        top.appendChild(v);
    }
    if (m.date) {
        const d = document.createElement("span");
        d.className = "mc-date";
        d.textContent = m.date;
        top.appendChild(d);
    }
    const t = document.createElement("div");
    t.className = "mc-title";
    t.textContent = m.title;
    card.append(top, t);
    if (m.icons.length) {
        const ic = document.createElement("div");
        ic.className = "uitems";
        m.icons.forEach((id) => {
            const it = byAny(id);
            if (!it) return;
            const im = document.createElement("img");
            im.src = it.img;
            im.alt = it.n;
            im.title = it.n;
            ic.appendChild(im);
        });
        if (ic.children.length) card.appendChild(ic);
    }
    m.rows.forEach(([type, txt], i) => {
        const r = document.createElement("div");
        r.className = "urow" + (i === 0 ? " first" : "");
        const g = document.createElement("span");
        g.className = "tag " + type;
        g.textContent = mailTagText(type);
        r.append(g, document.createTextNode(txt));
        card.appendChild(r);
    });
    return card;
}
function renderMail() {
    const box = $("mailList");
    if (!box) return;
    const st = mailState();
    const items = mailVisibleItems();
    const gifts = items.filter((m) => m.type === "gift");
    const updates = items.filter((m) => m.type === "update");
    const unclaimed = gifts.filter((m) => !st.claimed.includes(m.id));
    box.innerHTML = "";
    const clearBtn = $("mailClear");
    if (clearBtn) clearBtn.disabled = items.length === 0;
    const foot = document.querySelector(".mail-foot");
    if (foot) foot.hidden = items.length === 0;
    if (!items.length) {
        const empty = document.createElement("div");
        empty.className = "mail-empty";
        const b = document.createElement("b");
        b.textContent = "История пуста";
        empty.appendChild(b);
        box.appendChild(empty);
    } else {
        if (gifts.length) box.appendChild(mailSection("Подарки", gifts));
        if (updates.length) box.appendChild(mailSection("Обновления", updates));
    }
    if (mailFlash) {
        const t = mailFlash,
            bad = mailFlashBad;
        mailFlash = "";
        mailFlashBad = false;
        mailNote(t, bad ? "bad" : "good");
    } else if (unclaimed.length) {
        mailNote("Сначала заберите " + (unclaimed.length > 1 ? "все подарки." : "подарок."), "warn");
    } else mailNote("");
}
function openMail() {
    const ov = $("mailOv");
    if (!ov) return;
    const st = mailState();
    let changed = false;
    mailVisibleItems().forEach((m) => {
        if (!st.read.includes(m.id)) {
            st.read.push(m.id);
            changed = true;
        }
    });
    if (changed) saveMailState();
    mailFlash = "";
    mailFlashBad = false;
    renderMail();
    renderMailButton();
    ov.classList.add("on");
    document.body.classList.add("lock");
    snd(500, 0.05, "square");
}
function closeMail() {
    const ov = $("mailOv");
    if (!ov || !ov.classList.contains("on")) return;
    ov.classList.remove("on");
    const start = $("startMenu");
    if (!start || !start.classList.contains("on")) document.body.classList.remove("lock");
    if (typeof checkGameOver === "function") checkGameOver();
}
function mailIsOpen() {
    const ov = $("mailOv");
    return !!(ov && ov.classList.contains("on"));
}
function claimGift(id) {
    const st = mailState();
    if (st.claimed.includes(id)) return;
    const m = mailVisibleItems().find((x) => x.id === id && x.type === "gift");
    if (!m) return;
    if (typeof spinning !== "undefined" && spinning) {
        mailFlash = "Дождитесь окончания розыгрыша.";
        mailFlashBad = true;
        renderMail();
        return;
    }
    const need = mailExtraSlots(m.rewards);
    if (slotsOf(inv) + need > SL) {
        mailFlash = "Не хватает места в инвентаре — освободите место и заберите подарок.";
        mailFlashBad = true;
        snd(220, 0.15, "sawtooth");
        renderMail();
        return;
    }
    if (m.coins > 0) coins += m.coins;
    for (const rid in m.rewards) {
        const n = Math.max(0, Math.floor(+m.rewards[rid] || 0));
        if (!n || !by(rid)) continue;
        inv[rid] = (inv[rid] || 0) + n;
        got[rid] = 1;
    }
    st.claimed.push(id);
    if (!st.read.includes(id)) st.read.push(id);
    saveMailState();
    mailFlash = "Подарок получен!";
    mailFlashBad = false;
    snd(660, 0.1, "square");
    setTimeout(() => snd(880, 0.14, "square"), 110);
    if (typeof render === "function") render();
    renderMail();
    renderMailButton();
}
function clearMailHistory() {
    const st = mailState();
    const items = mailVisibleItems();
    if (!items.length) {
        renderMail();
        return;
    }
    const unclaimed = items.filter((m) => m.type === "gift" && !st.claimed.includes(m.id));
    if (unclaimed.length) {
        mailFlash = "Сначала заберите " + (unclaimed.length > 1 ? "все подарки" : "подарок") + " — иначе история не очистится.";
        mailFlashBad = true;
        snd(220, 0.15, "sawtooth");
        renderMail();
        const list = $("mailList");
        if (list) {
            list.querySelectorAll(".mail-card.gift.unclaimed").forEach((c) => {
                c.classList.remove("shake");
                void c.offsetWidth;
                c.classList.add("shake");
            });
            const first = list.querySelector(".mail-card.gift.unclaimed");
            if (first && first.scrollIntoView) first.scrollIntoView({ block: "center", behavior: "smooth" });
        }
        return;
    }
    items.forEach((m) => {
        if (!st.cleared.includes(m.id)) st.cleared.push(m.id);
    });
    saveMailState();
    mailFlash = "История очищена.";
    mailFlashBad = false;
    snd(560, 0.08, "square");
    renderMail();
    renderMailButton();
}
(function initMail() {
    const openBtn = $("mailOpen");
    if (openBtn) openBtn.onclick = openMail;
    const closeBtn = $("mailClose");
    if (closeBtn) closeBtn.onclick = closeMail;
    const ov = $("mailOv");
    if (ov) ov.addEventListener("click", (e) => { if (e.target === ov) closeMail(); });
    const clearBtn = $("mailClear");
    if (clearBtn) clearBtn.onclick = clearMailHistory;
    document.addEventListener("keydown", (e) => {
        if (e.key === "Escape" && mailIsOpen()) {
            closeMail();
            e.stopPropagation();
        }
    });
    renderMailButton();
})();
