/* Единое хранилище данных: localStorage на обычном сайте и Yandex Games SDK на платформе. */

const YANDEX_SDK_URL = "https://sdk.games.s3.yandex.net/sdk.js";
const YANDEX_STORAGE_FLUSH_MS = 3500; // лимит setData — 100 запросов за 5 минут
const YANDEX_SDK_TIMEOUT_MS = 5000;

class GameStorage {
    constructor() {
        this.mode = "local";
        this.ysdk = null;
        this.player = null;
        this._data = Object.create(null);
        this._pending = Object.create(null);
        this._ready = null;
        this._sdkLoad = null;
        this._flushTimer = 0;
        this._flushing = false;

        const flushOnHide = () => this.flush();
        window.addEventListener("pagehide", flushOnHide);
        window.addEventListener("beforeunload", flushOnHide);
        document.addEventListener("visibilitychange", () => {
            if (document.visibilityState === "hidden") this.flush();
        });
    }

    init() {
        if (!this._ready) this._ready = this._init();
        return this._ready;
    }

    async _init() {
        try {
            if (await this._initYandex()) return this;
        } catch (e) {}
        this.mode = "local";
        this.player = null;
        this._data = Object.create(null);
        return this;
    }

    _loadYandexSdk() {
        if (typeof YaGames !== "undefined") return Promise.resolve(true);
        // На обычном сайте верхнего уровня SDK не нужен и не загружается.
        if (window.self === window.top) return Promise.resolve(false);
        if (this._sdkLoad) return this._sdkLoad;

        this._sdkLoad = new Promise((resolve) => {
            const s = document.createElement("script");
            let done = false;
            const finish = () => {
                if (done) return;
                done = true;
                resolve(typeof YaGames !== "undefined");
            };
            s.src = YANDEX_SDK_URL;
            s.async = true;
            s.onload = finish;
            s.onerror = finish;
            document.head.appendChild(s);
            setTimeout(finish, YANDEX_SDK_TIMEOUT_MS);
        });
        return this._sdkLoad;
    }

    async _initYandex() {
        if (!(await this._loadYandexSdk())) return false;
        /* global YaGames */
        if (typeof YaGames === "undefined") return false;

        try {
            const ysdk = await Promise.race([
                YaGames.init(),
                new Promise((resolve) => setTimeout(() => resolve(null), YANDEX_SDK_TIMEOUT_MS)),
            ]);
            if (!ysdk) return false;
            this.ysdk = ysdk;

            const player = await ysdk.getPlayer();
            if (!player) return false;

            const data = await player.getData();
            this._data = Object.create(null);
            if (data && typeof data === "object") {
                for (const k in data) {
                    if (Object.prototype.hasOwnProperty.call(data, k) && data[k] != null) {
                        this._data[k] = String(data[k]);
                    }
                }
            }
            this.player = player;
            this.mode = "yandex";
            return true;
        } catch (e) {
            this.player = null;
            this.mode = "local";
            return false;
        }
    }

    getItem(key) {
        key = String(key);
        if (this.mode === "yandex") {
            return Object.prototype.hasOwnProperty.call(this._data, key) ? this._data[key] : null;
        }
        try {
            return window.localStorage.getItem(key);
        } catch (e) {
            return null;
        }
    }

    setItem(key, value) {
        key = String(key);
        const val = String(value);
        if (this.mode === "yandex") {
            this._data[key] = val;
            this._queue(key, val);
            return;
        }
        try {
            window.localStorage.setItem(key, val);
        } catch (e) {}
    }

    removeItem(key) {
        key = String(key);
        if (this.mode === "yandex") {
            delete this._data[key];
            this._queue(key, null);
            return;
        }
        try {
            window.localStorage.removeItem(key);
        } catch (e) {}
    }

    clear() {
        if (this.mode === "yandex") {
            const keys = Object.keys(this._data);
            this._data = Object.create(null);
            keys.forEach((k) => this._queue(k, null));
            return;
        }
        try {
            window.localStorage.clear();
        } catch (e) {}
    }

    _queue(key, value) {
        if (this.mode !== "yandex" || !this.player) return;
        this._pending[key] = value;
        this._scheduleFlush(YANDEX_STORAGE_FLUSH_MS);
    }

    _scheduleFlush(delay) {
        if (this._flushTimer) return;
        this._flushTimer = setTimeout(() => {
            this._flushTimer = 0;
            this.flush();
        }, delay);
    }

    async flush() {
        if (this.mode !== "yandex" || !this.player) return;
        if (this._flushTimer) {
            clearTimeout(this._flushTimer);
            this._flushTimer = 0;
        }
        if (this._flushing) return;
        const keys = Object.keys(this._pending);
        if (!keys.length) return;

        const payload = {};
        keys.forEach((k) => {
            payload[k] = this._pending[k];
        });
        this._pending = Object.create(null);
        this._flushing = true;
        let failed = false;
        try {
            await this.player.setData(payload, true);
        } catch (e) {
            failed = true;
            // Если сервер не принял данные, вернём их в очередь до следующей записи.
            keys.forEach((k) => {
                if (!Object.prototype.hasOwnProperty.call(this._pending, k)) {
                    this._pending[k] = payload[k];
                }
            });
        } finally {
            this._flushing = false;
            if (!failed && Object.keys(this._pending).length) {
                this._scheduleFlush(YANDEX_STORAGE_FLUSH_MS);
            }
        }
    }
}

const gameStorage = new GameStorage();
window.GameStorage = GameStorage;
window.gameStorage = gameStorage;
