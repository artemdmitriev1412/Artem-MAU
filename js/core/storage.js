/* Единое хранилище данных: Yandex Games SDK или localStorage. */

const YANDEX_DATA_KEY = "mcupgrade_storage";

class GameStorage {
    constructor() {
        this.backend = "local";
        this.cache = new Map();
        this.sdk = null;
        this.player = null;
        this._syncTimer = 0;
        this._flushing = null;
        this._flushAgain = false;

        this.ready = this._boot();

        const saveToServer = () => {
            if (this.backend === "yandex") this.flush();
        };
        window.addEventListener("pagehide", saveToServer);
        window.addEventListener("online", saveToServer);
        document.addEventListener("visibilitychange", () => {
            if (document.hidden) saveToServer();
        });
        window.addEventListener("storage", (e) => {
            if (this.backend !== "local") return;
            if (e.key === null) {
                this._loadLocal();
            } else if (e.newValue === null) {
                this.cache.delete(e.key);
            } else {
                this.cache.set(e.key, e.newValue);
            }
        });
    }

    async _boot() {
        const result = await this.init();
        if (document.readyState === "loading") {
            await new Promise((resolve) => {
                document.addEventListener("DOMContentLoaded", resolve, { once: true });
            });
        }
        return result;
    }

    async init() {
        const yandex =
            typeof window.YaGames !== "undefined" &&
            window.YaGames &&
            typeof window.YaGames.init === "function"
                ? window.YaGames
                : null;

        if (yandex) {
            try {
                this.sdk = await this._withTimeout(yandex.init(), 5000);
                this.player = await this._withTimeout(
                    this.sdk.getPlayer({ scopes: false }),
                    5000
                );
                const remote = await this._withTimeout(this.player.getData(), 5000);

                this.cache.clear();
                if (remote && typeof remote === "object") {
                    let data = remote[YANDEX_DATA_KEY];
                    if (typeof data === "string") {
                        try {
                            data = JSON.parse(data);
                        } catch (e) {
                            data = null;
                        }
                    }
                    if (data && typeof data === "object") {
                        for (const key of Object.keys(data)) {
                            const value = data[key];
                            if (value === undefined || value === null) continue;
                            this.cache.set(
                                key,
                                typeof value === "string" ? value : JSON.stringify(value)
                            );
                        }
                    }
                }

                this.backend = "yandex";
                return true;
            } catch (e) {
                console.warn(
                    "[storage] Yandex Games SDK недоступен, используем localStorage:",
                    e
                );
                this.sdk = null;
                this.player = null;
            }
        }

        this.backend = "local";
        this._loadLocal();
        return false;
    }

    _withTimeout(promise, timeoutMs) {
        return new Promise((resolve, reject) => {
            const timer = setTimeout(
                () => reject(new Error("Yandex Games SDK timeout")),
                timeoutMs
            );
            Promise.resolve(promise).then(
                (value) => {
                    clearTimeout(timer);
                    resolve(value);
                },
                (error) => {
                    clearTimeout(timer);
                    reject(error);
                }
            );
        });
    }

    _loadLocal() {
        this.cache.clear();
        try {
            for (let i = 0; i < localStorage.length; i++) {
                const key = localStorage.key(i);
                if (key == null) continue;
                const value = localStorage.getItem(key);
                if (value !== null) this.cache.set(key, value);
            }
        } catch (e) {}
    }

    whenReady(callback) {
        return callback ? this.ready.then(callback) : this.ready;
    }

    getItem(key) {
        key = String(key);
        return this.cache.has(key) ? this.cache.get(key) : null;
    }

    setItem(key, value) {
        key = String(key);
        value = String(value);
        this.cache.set(key, value);

        if (this.backend === "yandex" && this.player) {
            this._scheduleSync();
            return;
        }

        localStorage.setItem(key, value);
    }

    removeItem(key) {
        key = String(key);
        this.cache.delete(key);

        if (this.backend === "yandex" && this.player) {
            this._scheduleSync();
            return;
        }

        localStorage.removeItem(key);
    }

    _scheduleSync() {
        if (this.backend !== "yandex" || !this.player) return;
        clearTimeout(this._syncTimer);
        this._syncTimer = setTimeout(() => {
            this._syncTimer = 0;
            this.flush();
        }, 600);
    }

    flush() {
        if (this.backend !== "yandex" || !this.player) return Promise.resolve();
        clearTimeout(this._syncTimer);
        this._syncTimer = 0;

        if (this._flushing) {
            this._flushAgain = true;
            return this._flushing;
        }

        this._flushing = (async () => {
            try {
                do {
                    this._flushAgain = false;
                    const data = {};
                    for (const [key, value] of this.cache) data[key] = value;
                    await this.player.setData(
                        { [YANDEX_DATA_KEY]: JSON.stringify(data) },
                        true
                    );
                } while (this._flushAgain);
            } catch (e) {
                console.warn(
                    "[storage] Не удалось сохранить данные в Yandex Games:",
                    e
                );
            } finally {
                this._flushing = null;
            }
        })();

        return this._flushing;
    }
}

const storage = new GameStorage();
