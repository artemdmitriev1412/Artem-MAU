/* Пауза игры по событиям Yandex Games SDK и при скрытии вкладки. */

let gamePaused = false;
const pauseReasons = new Set();

function syncGamePause() {
    const paused = pauseReasons.size > 0;
    if (paused === gamePaused) return;
    gamePaused = paused;
    document.documentElement.classList.toggle("game-paused", paused);
    const ov = document.getElementById("pauseOv");
    if (ov) ov.hidden = !paused;
    if (typeof setSoundPaused === "function") setSoundPaused(paused);
    if (paused) {
        const tip = document.getElementById("tip");
        if (tip) tip.style.display = "none";
    }
}

function setGamePauseReason(reason, on) {
    if (on) pauseReasons.add(reason);
    else pauseReasons.delete(reason);
    syncGamePause();
}

function pauseGameFromSdk() {
    setGamePauseReason("sdk", true);
}

function resumeGameFromSdk() {
    setGamePauseReason("sdk", false);
}

function initYandexPause() {
    const ysdk = typeof gameStorage !== "undefined" && gameStorage ? gameStorage.ysdk : null;
    if (!ysdk || typeof ysdk.on !== "function") return;
    try {
        ysdk.on("game_api_pause", pauseGameFromSdk);
        ysdk.on("game_api_resume", resumeGameFromSdk);
    } catch (e) {}
}

function blockInputWhilePaused(e) {
    if (!gamePaused) return;
    e.preventDefault();
    e.stopImmediatePropagation();
}

["pointerdown", "mousedown", "touchstart", "click", "dblclick", "keydown", "keypress", "keyup"].forEach((type) => {
    window.addEventListener(type, blockInputWhilePaused, true);
});

document.addEventListener("visibilitychange", () => {
    setGamePauseReason("hidden", document.hidden);
});

if (document.hidden) {
    pauseReasons.add("hidden");
    syncGamePause();
}
initYandexPause();
