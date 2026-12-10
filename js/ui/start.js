/* Главное меню: панорама, выбор режима и доступ к читам. */

const MODE_KEY = "mcw_mode";
const MODE_NAMES = { creative: "Творческий", hardcore: "Хардкор" };
let GAME_MODE = "";

function readGameMode() {
    try {
        const m = localStorage.getItem(MODE_KEY);
        return m === "creative" || m === "hardcore" ? m : "";
    } catch (e) {
        return "";
    }
}
function modeName(m) {
    return MODE_NAMES[m] || "";
}
function setModeBadge(m) {
    const t = $("mnuModeTxt");
    if (t) t.textContent = modeName(m) || "не выбран";
}
function applyGameMode(m) {
    GAME_MODE = m === "creative" || m === "hardcore" ? m : "";
    document.body.classList.toggle("mode-creative", GAME_MODE === "creative");
    document.body.classList.toggle("mode-hardcore", GAME_MODE === "hardcore");
    setModeBadge(GAME_MODE);
    if (GAME_MODE === "hardcore") {
        const adm = $("adm");
        if (adm) adm.classList.remove("on");
    }
    if (typeof ownerTab === "function") ownerTab(GAME_MODE === "creative");
}
function saveGameMode(m) {
    try {
        localStorage.setItem(MODE_KEY, m);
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
    if (m) {
        saveGameMode(m);
        applyGameMode(m);
    }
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
            startMenuClose(m);
        });
    });
    const cont = $("startContinue");
    if (cont) {
        cont.addEventListener("click", () => {
            const m = readGameMode();
            if (!m) return;
            if (typeof snd === "function") snd(560, 0.08, "square");
            startMenuClose(m);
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
