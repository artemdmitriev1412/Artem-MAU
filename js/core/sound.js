/* Синтез коротких звуковых эффектов. */

let soundPaused = false;
const liveSounds = new Set();

function stopAllSounds() {
    liveSounds.forEach((o) => {
        try {
            o.stop();
        } catch (e) {}
    });
    liveSounds.clear();
}

function setSoundPaused(paused) {
    soundPaused = !!paused;
    if (!ac) return;
    if (soundPaused) {
        stopAllSounds();
        if (ac.state === "running") ac.suspend().catch(() => {});
    } else if (ac.state === "suspended") {
        ac.resume().catch(() => {});
    }
}

function snd(f, d, t, f2) {
    try {
        if (soundPaused) return;
        const level = typeof settingsState === "function" ? settingsState().volume : 1;
        if (!(level > 0)) return;
        ac = ac || new AudioContext();
        if (ac.state === "suspended") ac.resume().catch(() => {});
        const o = ac.createOscillator(),
            g = ac.createGain();
        o.type = t;
        o.frequency.value = f;
        if (f2) o.frequency.linearRampToValueAtTime(f2, ac.currentTime + d);
        g.gain.setValueAtTime(0.12 * level, ac.currentTime);
        g.gain.linearRampToValueAtTime(0, ac.currentTime + d);
        o.connect(g);
        g.connect(ac.destination);
        liveSounds.add(o);
        o.onended = () => liveSounds.delete(o);
        o.start();
        o.stop(ac.currentTime + d);
    } catch (e) {}
}
