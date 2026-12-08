/* Каталог предметов, декоративные иконки и монета. */

const ITEMS = [
    { id: "dirt", n: "Земля", v: 1 },
    { id: "sand", n: "Песок", v: 2 },
    { id: "snowblock", n: "Снежный блок", v: 4 },
    { id: "cobble", n: "Булыжник", v: 2 },
    { id: "coal", n: "Уголь", v: 6, nw: 1 },
    { id: "apple", n: "Яблоко", v: 5 },
    { id: "copper", n: "Медный слиток", v: 6, nw: 1 },
    { id: "iron", n: "Железный слиток", v: 9, nw: 1 },
    { id: "gunp", n: "Порох", v: 9 },
    { id: "lapis", n: "Лазурит", v: 10, nw: 1 },
    { id: "blaze", n: "Огненный стержень", v: 12 },
    { id: "blazep", n: "Огненный порошок", v: 7, c: 1 },
    { id: "gold", n: "Золотой слиток", v: 15, nw: 1 },
    { id: "quartz", n: "Кварц", v: 14, nw: 1 },
    { id: "red", n: "Редстоун", v: 18, nw: 1 },
    { id: "amet", n: "Аметист", v: 20 },
    { id: "obs", n: "Обсидиан", v: 22 },
    { id: "pearl", n: "Жемчуг Края", v: 27 },
    { id: "dia", n: "Алмаз", v: 35, nw: 1 },
    { id: "em", n: "Изумруд", v: 48, nw: 1 },
    { id: "egg", n: "Яйцо дракона", v: 100 },
    { id: "debris", n: "Древние обломки", v: 65 },
    /* дерево: ценность по крафту — 1 бревно = 4 доски, 2 доски = 4 палки */
    { id: "log", n: "Бревно", v: 4 },
    { id: "planks", n: "Доски", v: 1, c: 1 },
    { id: "stick", n: "Палка", v: 0.5, c: 1, sv: 0.5 },
    { id: "snowball", n: "Снежок", v: 1 },
    { id: "glass", n: "Стекло", v: 4 },
    { id: "charcoal", n: "Древесный уголь", v: 5 },
    { id: "scrap", n: "Незеритовый лом", v: 77.5 },
    { id: "neth", n: "Незеритовый слиток", v: 425, c: 1 },
    { id: "brick", n: "Кирпич", v: 4 },
    /* руды: на колесе и в магазине, плавятся в печи в слитки и самоцветы */
    { id: "coalore", n: "Угольная руда", v: 4 },
    { id: "copperore", n: "Медная руда", v: 4 },
    { id: "ironore", n: "Железная руда", v: 6 },
    { id: "lapisore", n: "Лазуритовая руда", v: 7 },
    { id: "quartzore", n: "Кварцевая руда", v: 10 },
    { id: "redore", n: "Редстоуновая руда", v: 13 },
    { id: "goldore", n: "Золотая руда", v: 11 },
    { id: "diaore", n: "Алмазная руда", v: 26 },
    { id: "emore", n: "Изумрудная руда", v: 40 },
    { id: "torch", n: "Факел", v: 2, c: 1 },
    { id: "tnt", n: "ТНТ", v: 63, c: 1 },
    { id: "gapple", n: "Золотое яблоко", v: 145, c: 1 },
    { id: "eye", n: "Око Края", v: 40, c: 1 },
    { id: "iblock", n: "Железный блок", v: 81, c: 1 },
    { id: "gblock", n: "Золотой блок", v: 135, c: 1 },
    { id: "dblock", n: "Алмазный блок", v: 315, c: 1 },
    /* --- блоки из остальных руд: 9 материала → блок (кварц — 4) --- */
    { id: "coalblock", n: "Угольный блок", v: 54, c: 1 },
    { id: "cublock", n: "Медный блок", v: 54, c: 1 },
    { id: "lapblock", n: "Лазуритовый блок", v: 90, c: 1 },
    { id: "qblock", n: "Кварцевый блок", v: 56, c: 1 },
    { id: "redblock", n: "Редстоуновый блок", v: 162, c: 1 },
    { id: "eblock", n: "Изумрудный блок", v: 432, c: 1 },
    { id: "wpick", n: "Деревянная кирка", v: 6, c: 1 },
    { id: "spick", n: "Каменная кирка", v: 9, c: 1 },
    { id: "ipick", n: "Железная кирка", v: 34, c: 1 },
    { id: "dpick", n: "Алмазная кирка", v: 127.5, c: 1 },
    { id: "wsword", n: "Деревянный меч", v: 4, c: 1 },
    { id: "ssword", n: "Каменный меч", v: 6, c: 1 },
    { id: "isword", n: "Железный меч", v: 22.5, c: 1 },
    { id: "dsword", n: "Алмазный меч", v: 85, c: 1 },
    /* --- блоки из металлов: только предметы, которые есть в Minecraft --- */
    { id: "nblock", n: "Незеритовый блок", v: 3825, c: 1, s: 910 },
    { id: "bedrock", n: "Бедрок", v: 100000, smin: 100000, smax: 110000, nw: 1, secret: 1 },
];
ITEMS.sort((a, b) => a.v - b.v);
/* иконки предметов — готовые PNG-файлы, по одному на предмет */
ITEMS.forEach((i) => {
    i.img = `assets/img/items/${i.id}.png`;
});
/* иконки удалённых предметов — чтобы в интерфейсе (меню, сундук, обновления) всё осталось как было */
const DECO = {
    table: { n: "Верстак", img: "assets/img/deco/table.png" },
    chest: { n: "Сундук", img: "assets/img/deco/chest.png" },
    furnace: { n: "Печь", img: "assets/img/deco/furnace.png" },
    eapple: { n: "Зачарованное золотое яблоко", img: "assets/img/deco/eapple.png" },
};
const dirtTile = "assets/img/dirt.png";
/* --- монета: валюта магазина (золотой кружок с ободком и бликом) --- */
const coinImg = "assets/img/coin.png";
const by = (id) => ITEMS.find((i) => i.id === id);
/* предмет для иконок: обычный или «декоративный» (удалённый из игры, но его иконка нужна в UI) */
const byAny = (id) => by(id) || DECO[id] || null;
/* у некоторых предметов цена продажи не фиксирована, а выбирается из диапазона */
const sellRange = (id) => {
    const it = by(id);
    return it && it.smin != null && it.smax != null ? [it.smin, it.smax] : null;
};
/* фон — затемнённая земля, как в Minecraft */
document.body.style.backgroundImage = `radial-gradient(1100px 620px at 50% -12%, rgba(61,220,138,.10), transparent 62%), radial-gradient(900px 520px at 50% 112%, rgba(242,201,107,.07), transparent 62%), linear-gradient(#080b0eeb, #060809f7), url(${dirtTile})`;
document.body.style.backgroundSize = "auto, auto, auto, 128px";
document.body.style.backgroundAttachment = "fixed, fixed, fixed, fixed";
document.body.style.backgroundRepeat = "no-repeat, no-repeat, no-repeat, repeat";
