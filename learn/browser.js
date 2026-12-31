
const find = selector => document.querySelector(selector);
const all = selector => [...document.querySelectorAll(selector)];
function read(key) {
    try { return localStorage.getItem("retak.learn." + key); }
    catch { return null; }
}
function store(key, value) {
    try { localStorage.setItem("retak.learn." + key, value); return true; }
    catch { return false; }
}
function element(tag, text, cls) {
    const node = document.createElement(tag);
    if (text !== undefined) node.textContent = text;
    if (cls) node.className = cls;
    return node;
}
if (read("theme") === "gece") document.documentElement.dataset.theme = "gece";
find("#tema").addEventListener("click", () => store("theme", document.documentElement.dataset.theme));
function closeMenu() {
    find("#nav").classList.remove("open");
    find("#menu").setAttribute("aria-expanded", "false");
}
find("#menu").addEventListener("click", () => find("#menu").setAttribute("aria-expanded",
    String(find("#nav").classList.contains("open"))));
find("#nav").addEventListener("click", closeMenu);
document.addEventListener("keydown", event => {
    if (event.key === "Escape" && find("#nav").classList.contains("open")) {
        closeMenu();
        find("#menu").focus();
    }
});
for (const button of all(".copy")) {
    button.addEventListener("click", async () => {
        const code = button.closest(".code").querySelector("code");
        try {
            await navigator.clipboard.writeText(code.textContent);
            button.textContent = "Kopyalandı";
        } catch {
            window.getSelection().selectAllChildren(code);
            button.textContent = "Seçildi";
        }
        setTimeout(() => button.textContent = "Kopyala", 1800);
    });
}
