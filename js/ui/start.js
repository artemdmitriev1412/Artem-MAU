/* Главное меню: панорама, выбор режима и доступ к безлимиту. */

const MODE_NAMES = { creative: "Творческий", hardcore: "Хардкор" };

function readGameMode() {
    return storedGameMode();
}
function modeName(m) {
    return MODE_NAMES[m] || "";
}
function setModeBadge(m) {
    const t = $("mnuModeTxt");
    if (t) t.textContent = modeName(m) || "не выбран";
}
function startNote(t) {
    const e = $("startNote");
    if (!e) return;
    e.textContent = t || "";
    e.hidden = !t;
}
function worldBusy() {
    return typeof spinning !== "undefined" && (spinning || clkBusy || fBusy);
}
function requestMode(m) {
    if (m !== GAME_MODE && worldBusy()) {
        startNote("Дождитесь окончания действия, затем смените мир.");
        return;
    }
    startMenuClose(m);
}
function applyGameMode(m) {
    const next = m === "creative" || m === "hardcore" ? m : "";
    const prev = GAME_MODE;
    const changed = next !== prev;
    const firstChoice = !prev && !!next;
    let reload = false;

    if (changed && next) {
        if (prev) {
            // Сначала сохраняем уходящий мир в его собственный слот,
            // затем загружаем мир выбранного режима.
            saveWorldFor(prev);
            if (typeof dbSave === "function") dbSave(true);
            reload = true;
        } else if (firstChoice) {
            // До выбора режима прогресс лежал в общем слоте — отдаём его
            // первому выбранному режиму, а не копируем в оба мира.
            reload = !!parseSave(modeSaveKey(next));
            if (!reload) saveWorldFor(next);
        }
        clearLegacySave();
        saveGameMode(next);
        GAME_MODE = next;
        if (typeof cloudUseMode === "function") cloudUseMode(next);
    }

    suppressSave = true;
    try {
        document.body.classList.toggle("mode-creative", GAME_MODE === "creative");
        document.body.classList.toggle("mode-hardcore", GAME_MODE === "hardcore");
        setModeBadge(GAME_MODE);
        if (typeof ownerTab === "function") ownerTab(GAME_MODE === "creative");
        if (reload) loadWorldForMode(next);
    } finally {
        suppressSave = false;
    }
    if (typeof renderMailButton === "function") renderMailButton();
    if (changed && next) save();
}
function saveGameMode(m) {
    try {
        gameStorage.setItem(MODE_KEY, m);
    } catch (e) {}
}
function startMenuOpen() {
    const el = $("startMenu");
    if (!el) return;
    const saved = readGameMode();
    el.querySelectorAll(".mode-card").forEach((c) => {
        const on = c.dataset.mode === saved;
        c.classList.toggle("sel", on);
        c.setAttribute("aria-pressed", on ? "true" : "false");
    });
    const cont = $("startContinue");
    if (cont) {
        cont.hidden = !saved;
        if (saved) cont.textContent = "Продолжить";
    }
    startNote("");
    el.classList.add("on");
    el.inert = false;
    document.body.classList.add("lock");
    const wrap = document.querySelector(".wrap");
    if (wrap) wrap.inert = true;
    if (typeof hideAppUpdate === "function") hideAppUpdate();
    setModeBadge(saved || GAME_MODE);
}
function startMenuClose(m) {
    const el = $("startMenu");
    if (el) {
        if (el.contains(document.activeElement)) document.activeElement.blur();
        el.inert = true;
        el.classList.remove("on");
    }
    document.body.classList.remove("lock");
    const wrap = document.querySelector(".wrap");
    if (wrap) wrap.inert = false;
    if (m) applyGameMode(m);
    if (typeof showUpd === "function") showUpd();
    if (typeof checkGameOver === "function") checkGameOver();
    if (typeof renderAppUpdate === "function") renderAppUpdate();
}
function initStartMenu() {
    const el = $("startMenu");
    if (!el) return;
    el.querySelectorAll(".mode-card").forEach((card) => {
        card.addEventListener("click", () => {
            const m = card.dataset.mode;
            if (m !== "creative" && m !== "hardcore") return;
            if (typeof snd === "function") snd(m === "creative" ? 560 : 330, 0.08, "square");
            requestMode(m);
        });
    });
    const cont = $("startContinue");
    if (cont) {
        cont.addEventListener("click", () => {
            const m = readGameMode();
            if (!m) return;
            if (typeof snd === "function") snd(560, 0.08, "square");
            requestMode(m);
        });
    }
    const sw = $("mnuModeSwitch");
    if (sw) {
        sw.addEventListener("click", () => {
            if (typeof closeMenu === "function") closeMenu();
            startMenuOpen();
        });
    }
}

GAME_MODE = readGameMode();
document.body.classList.toggle("mode-creative", GAME_MODE === "creative");
document.body.classList.toggle("mode-hardcore", GAME_MODE === "hardcore");
initStartMenu();
setModeBadge(GAME_MODE);
// Главное меню показываем только при первом запуске, когда режим ещё не выбран.
// Иначе после обновления страницы сразу возвращаемся на последнюю вкладку.
if ((typeof CATALOG_ONLY === "undefined" || !CATALOG_ONLY) && !readGameMode()) startMenuOpen();
