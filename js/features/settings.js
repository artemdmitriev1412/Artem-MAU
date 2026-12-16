/* Настройки: тёмная/светлая тема, громкость звуков и фоновый снег. */

const SETTINGS_KEY = "mcw_settings";
let settingsCache = null;

function settingsState() {
    if (settingsCache) return settingsCache;
    let raw = null;
    try {
        raw = JSON.parse(localStorage.getItem(SETTINGS_KEY) || "null");
    } catch (e) {}
    const rawVolume = raw && raw.volume != null ? Number(raw.volume) : NaN;
    settingsCache = {
        theme: raw && raw.theme === "light" ? "light" : "dark",
        snow: !!(raw && raw.snow),
        volume: isFinite(rawVolume) ? Math.max(0, Math.min(1, rawVolume)) : 1,
    };
    return settingsCache;
}
function saveSettings() {
    if (!settingsCache) return;
    try {
        localStorage.setItem(SETTINGS_KEY, JSON.stringify(settingsCache));
    } catch (e) {}
}
function applyTheme() {
    const light = settingsState().theme === "light";
    document.documentElement.classList.toggle("theme-light", light);
    if (document.body) document.body.classList.toggle("theme-light", light);
}
function snowLayer() {
    let layer = $("snowLayer");
    if (layer) return layer;
    layer = document.createElement("div");
    layer.id = "snowLayer";
    layer.className = "snow-layer";
    layer.setAttribute("aria-hidden", "true");
    document.body.appendChild(layer);
    return layer;
}
function buildSnow() {
    const layer = snowLayer();
    if (layer.childElementCount) return layer;
    const count = window.innerWidth <= 520 ? 26 : 44;
    for (let i = 0; i < count; i++) {
        const img = document.createElement("img");
        img.className = "snow-flake";
        img.src = "assets/img/items/snowball.png";
        img.alt = "";
        img.draggable = false;
        const size = Math.round(11 + Math.random() * 4);
        const dur = 8 + Math.random() * 8;
        const drift = (Math.random() * 2 - 1) * 110;
        const driftEnd = drift * -0.6 + (Math.random() * 2 - 1) * 50;
        img.style.width = size + "px";
        img.style.height = size + "px";
        img.style.setProperty("--x", (Math.random() * 100).toFixed(2) + "vw");
        img.style.setProperty("--drift", drift.toFixed(0) + "px");
        img.style.setProperty("--drift-end", driftEnd.toFixed(0) + "px");
        img.style.opacity = (0.55 + Math.random() * 0.4).toFixed(2);
        img.style.animationDuration = dur.toFixed(2) + "s";
        img.style.animationDelay = (-Math.random() * dur).toFixed(2) + "s";
        layer.appendChild(img);
    }
    return layer;
}
function applySnow() {
    const on = settingsState().snow;
    if (on) buildSnow();
    const layer = $("snowLayer");
    if (layer) layer.classList.toggle("on", on);
}
function renderSettings() {
    const st = settingsState();
    document.querySelectorAll(".theme-opt").forEach((b) => {
        const on = b.dataset.theme === st.theme;
        b.classList.toggle("on", on);
        b.setAttribute("aria-pressed", on ? "true" : "false");
    });
    const sw = $("snowSwitch");
    if (sw) {
        sw.classList.toggle("on", st.snow);
        sw.setAttribute("aria-checked", st.snow ? "true" : "false");
    }
    const pct = Math.round(st.volume * 100);
    const range = $("soundRange"),
        val = $("soundVal");
    if (range) {
        range.value = String(pct);
        range.setAttribute("aria-valuetext", pct + "%");
    }
    if (val) val.textContent = pct + "%";
}
function setVolume(v) {
    const n = Number(v);
    settingsState().volume = isFinite(n) ? Math.max(0, Math.min(1, n)) : 1;
    saveSettings();
    renderSettings();
}
function setTheme(theme) {
    const next = theme === "light" ? "light" : "dark";
    settingsState().theme = next;
    applyTheme();
    saveSettings();
    renderSettings();
}
function setSnow(on) {
    settingsState().snow = !!on;
    applySnow();
    saveSettings();
    renderSettings();
}
function openSettings() {
    const ov = $("settingsOv");
    if (!ov) return;
    renderSettings();
    ov.classList.add("on");
    document.body.classList.add("lock");
    if (typeof snd === "function") snd(500, 0.05, "square");
}
function closeSettings() {
    const ov = $("settingsOv");
    if (!ov || !ov.classList.contains("on")) return;
    ov.classList.remove("on");
    const start = $("startMenu");
    if (!start || !start.classList.contains("on")) document.body.classList.remove("lock");
    if (typeof checkGameOver === "function") checkGameOver();
}
function settingsIsOpen() {
    const ov = $("settingsOv");
    return !!(ov && ov.classList.contains("on"));
}
async function resetProgressFromSettings() {
    if (typeof spinning !== "undefined" && (spinning || clkBusy || fBusy)) return;
    const ok = await confirmAction({
        title: "Сбросить прогресс?",
        text: "Весь прогресс текущего режима будет удалён: предметы, монеты, сундук и улучшения. Это действие нельзя отменить.",
        confirmLabel: "Сбросить",
        danger: true,
    });
    if (!ok) return;
    if (typeof spinning !== "undefined" && (spinning || clkBusy || fBusy)) return;
    resetGameState();
    save();
    closeSettings();
    setTab("roulette");
    if (typeof admRefresh === "function") admRefresh();
    if (typeof admMsg === "function") admMsg("Прогресс сброшен.");
    if (typeof snd === "function") snd(330, 0.08, "square");
}
(function initSettings() {
    applyTheme();
    applySnow();
    renderSettings();
    const openBtn = $("settingsOpen");
    if (openBtn) openBtn.onclick = openSettings;
    const closeBtn = $("settingsClose");
    if (closeBtn) closeBtn.onclick = closeSettings;
    const ov = $("settingsOv");
    if (ov) ov.addEventListener("click", (e) => { if (e.target === ov) closeSettings(); });
    document.querySelectorAll(".theme-opt").forEach((b) => {
        b.onclick = () => {
            const theme = b.dataset.theme;
            if (theme !== settingsState().theme) {
                setTheme(theme);
                if (typeof snd === "function") snd(560, 0.05, "square");
            }
        };
    });
    const sw = $("snowSwitch");
    if (sw) {
        sw.onclick = () => {
            const on = !settingsState().snow;
            setSnow(on);
            if (typeof snd === "function") snd(on ? 620 : 420, 0.05, "square");
        };
    }
    const range = $("soundRange");
    if (range) {
        range.oninput = () => setVolume((+range.value || 0) / 100);
        range.onchange = () => {
            if (settingsState().volume > 0 && typeof snd === "function") snd(620, 0.06, "square");
        };
    }
    const resetBtn = $("settingsReset");
    if (resetBtn) resetBtn.onclick = resetProgressFromSettings;
    document.addEventListener("keydown", (e) => {
        if (e.key === "Escape" && settingsIsOpen()) {
            closeSettings();
            e.stopPropagation();
        }
    });
})();
