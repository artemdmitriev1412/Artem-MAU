/* Загрузка игры после инициализации хранилища и сообщение о готовности в Yandex Games. */

document.addEventListener("contextmenu", (e) => e.preventDefault());

const GAME_SCRIPTS = [
    "js/core/utils.js",
    "js/data/items.js",
    "js/core/state.js",
    "js/core/achievements.js",
    "js/core/save.js",
    "js/core/sound.js",
    "js/core/pause.js",
    "js/features/confirm.js",
    "js/features/events.js",
    "js/core/cloud.js",
    "js/features/wheel.js",
    "js/features/clicker.js",
    "js/features/craft.js",
    "js/features/furnace.js",
    "js/features/chest.js",
    "js/features/economy.js",
    "js/features/offers.js",
    "js/data/updates.js",
    "js/data/gifts.js",
    "js/features/updates.js",
    "js/features/mail.js",
    "js/features/settings.js",
    "js/core/version-check.js",
    "js/ui/menu.js",
    "js/ui/icons.js",
    "js/ui/start.js",
    "js/admin/admin.js",
    "js/main.js",
    "js/effects/tap.js",
];

function loadGameScripts(list) {
    return new Promise((resolve) => {
        if (!list.length) {
            resolve(true);
            return;
        }
        let left = list.length;
        let ok = true;
        const done = (src, success) => {
            if (!success) {
                ok = false;
                console.error("[boot] Не удалось загрузить", src);
            }
            if (--left === 0) resolve(ok);
        };
        list.forEach((src) => {
            const s = document.createElement("script");
            s.src = src;
            s.async = false; // загрузка параллельно, выполнение строго по порядку
            s.onload = () => done(src, true);
            s.onerror = () => done(src, false);
            document.body.appendChild(s);
        });
    });
}

function notifyYandexGameReady() {
    if (typeof YaGames === "undefined") return;
    const ysdk = gameStorage.ysdk;
    if (!ysdk || !ysdk.features) return;
    const loading = ysdk.features.LoadingAPI;
    if (loading && typeof loading.ready === "function") {
        try {
            loading.ready();
        } catch (e) {}
    }
}

(async () => {
    await gameStorage.init();
    await loadGameScripts(GAME_SCRIPTS);
    if (document.readyState === "complete") notifyYandexGameReady();
    else window.addEventListener("load", notifyYandexGameReady, { once: true });
})();
