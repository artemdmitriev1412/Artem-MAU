/* Подтверждение действий и дорогих покупок. */

let confirmResolve = null;
let confirmReturnFocus = null;

function confirmIsOpen() {
    const ov = $("confirmOv");
    return !!(ov && ov.classList.contains("on"));
}
function confirmCoinDetail(n) {
    return '<img src="' + coinImg + '" alt="">' + money(n) + " " + coinsWord(n);
}
function confirmItemDetail(n, id) {
    const it = by(id);
    return it ? '<img src="' + it.img + '" alt="">' + n + " × " + it.n : "";
}
function confirmAction(opts) {
    opts = opts || {};
    const ov = $("confirmOv");
    if (!ov) return Promise.resolve(window.confirm(opts.text || opts.title || "Продолжить?"));
    if (confirmIsOpen()) closeConfirm(false);
    return new Promise((resolve) => {
        confirmResolve = resolve;
        confirmReturnFocus = document.activeElement;
        $("confirmTitle").textContent = opts.title || "Подтверждение";
        $("confirmText").textContent = opts.text || "";
        const detail = $("confirmDetail");
        if (opts.detailHtml) {
            detail.innerHTML = opts.detailHtml;
            detail.hidden = false;
        } else {
            detail.textContent = "";
            detail.hidden = true;
        }
        const ok = $("confirmOk"),
            cancel = $("confirmCancel");
        ok.textContent = opts.confirmLabel || "Подтвердить";
        cancel.textContent = opts.cancelLabel || "Отмена";
        ov.classList.toggle("danger", !!opts.danger);
        ov.classList.add("on");
        document.body.classList.add("lock");
        const target = opts.danger ? cancel : ok;
        requestAnimationFrame(() => {
            try {
                target.focus({ preventScroll: true });
            } catch (e) {}
        });
    });
}
function closeConfirm(result) {
    const ov = $("confirmOv");
    if (!ov || !ov.classList.contains("on")) return;
    ov.classList.remove("on");
    const resolve = confirmResolve,
        focusEl = confirmReturnFocus;
    confirmResolve = null;
    confirmReturnFocus = null;
    const start = $("startMenu"),
        upd = $("upd"),
        gob = $("gob");
    const keepLock =
        (typeof settingsIsOpen === "function" && settingsIsOpen()) ||
        (typeof mailIsOpen === "function" && mailIsOpen()) ||
        (upd && upd.classList.contains("on")) ||
        (gob && gob.classList.contains("on")) ||
        (start && start.classList.contains("on"));
    if (!keepLock) document.body.classList.remove("lock");
    if (resolve) resolve(!!result);
    if (focusEl && document.contains(focusEl) && typeof focusEl.focus === "function") {
        try {
            focusEl.focus({ preventScroll: true });
        } catch (e) {}
    }
}
(function initConfirm() {
    const ov = $("confirmOv");
    if (!ov) return;
    $("confirmCancel").onclick = () => closeConfirm(false);
    $("confirmOk").onclick = () => closeConfirm(true);
    ov.addEventListener("click", (e) => {
        if (e.target === ov) closeConfirm(false);
    });
    document.addEventListener(
        "keydown",
        (e) => {
            if (!confirmIsOpen()) return;
            if (e.key === "Escape") {
                e.preventDefault();
                e.stopImmediatePropagation();
                closeConfirm(false);
                return;
            }
            if (e.key === "Tab") {
                const f = [...ov.querySelectorAll("button:not(:disabled)")];
                if (!f.length) return;
                const i = f.indexOf(document.activeElement);
                if (e.shiftKey) {
                    if (i <= 0) {
                        e.preventDefault();
                        f[f.length - 1].focus();
                    }
                } else if (i === f.length - 1) {
                    e.preventDefault();
                    f[0].focus();
                }
            }
        },
        true
    );
})();
