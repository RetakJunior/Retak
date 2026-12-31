
// Retak 0.5 tarayıcı komutlarının kapsamadığı pano, adres ve yerel kayıt işlemleri.
(() => {
    const find = selector => document.querySelector(selector);
    const all = selector => [...document.querySelectorAll(selector)];
    const cards = all(".card");
    const steps = all(".steps a");
    const meter = all("#meter i");
    const title = document.title;
    const completed = new Set();

    function store(key, value) {
        try {
            localStorage.setItem("retak.learn." + key, value);
        } catch { /* Kayıt kapalıyken bu sekmede devam et. */ }
    }

    try {
        if (localStorage.getItem("retak.learn.theme") === "gece") {
            document.documentElement.dataset.theme = "gece";
        }
        for (const card of cards) {
            if (localStorage.getItem("retak.learn." + card.hash)) completed.add(card.hash);
        }
    } catch { /* Yerel depolama isteğe bağlıdır. */ }

    find("#tema").addEventListener("click", () => store("theme", document.documentElement.dataset.theme));
    const menu = find("#menu");
    const nav = find("#nav");
    function syncMenu() {
        menu.setAttribute("aria-expanded", String(nav.classList.contains("open")));
    }
    menu.addEventListener("click", syncMenu);
    nav.addEventListener("click", syncMenu);
    document.addEventListener("keydown", event => {
        if (event.key === "Escape" && nav.classList.contains("open")) {
            nav.classList.remove("open");
            syncMenu();
            menu.focus();
        }
    });

    function progress() {
        find("#score").textContent = completed.size;
        cards.forEach((card, i) => {
            const done = completed.has(card.hash);
            card.classList.toggle("done", done);
            steps[i].classList.toggle("done", done);
            card.querySelector(".status").textContent = done ? "✓" : "";
            meter[i].classList.toggle("done", i < completed.size);
        });
        const start = find("#start");
        const next = cards.find(card => !completed.has(card.hash));
        start.href = next ? next.hash : "#dersler";
        if (completed.size) {
            start.querySelector("span").textContent = next ? "Devam et" : "Dersleri tekrarla";
        }
    }

    function navigate() {
        const index = cards.findIndex(card => card.hash === location.hash);
        const page = find("article:target");
        document.title = page ? page.querySelector("h1").textContent + " · Retak" : title;
        for (const step of steps) step.removeAttribute("aria-current");
        if (index >= 0) {
            steps[index].setAttribute("aria-current", "page");
            find("#prev").href = cards[index - 1]?.hash || "#dersler";
            find("#prev").textContent = index ? "← Önceki ders" : "← Dersler";
            find("#next").href = cards[index + 1]?.hash || "#dersler";
            find("#next").textContent = cards[index + 1] ? "Sonraki ders →" : "Tüm dersler →";
        }
        if (page) {
            window.scrollTo(0, 0);
            page.tabIndex = -1;
            page.focus({preventScroll:true});
        }
    }

    for (const quiz of all(".quiz")) {
        quiz.addEventListener("click", event => {
            const choice = event.target.closest("button");
            if (!choice) return;
            const correct = choice.hasAttribute("data-correct");
            for (const button of quiz.querySelectorAll("button")) button.classList.remove("right", "wrong");
            choice.classList.add(correct ? "right" : "wrong");
            quiz.querySelector(".success").hidden = !correct;
            quiz.querySelector(".retry").hidden = correct;
            if (correct) {
                const hash = "#" + quiz.closest("article").id;
                completed.add(hash);
                store(hash, "1");
                progress();
            }
        });
    }

    for (const button of all(".copy")) {
        button.addEventListener("click", async () => {
            const code = button.closest(".code").querySelector("code");
            try {
                await navigator.clipboard.writeText(code.textContent);
                button.textContent = "Kopyalandı";
            } catch {
                const selection = window.getSelection();
                selection.selectAllChildren(code);
                button.textContent = "Seçildi";
            }
            setTimeout(() => button.textContent = "Kopyala", 1800);
        });
    }
    progress();
    window.addEventListener("hashchange", navigate);
    navigate();
})();
