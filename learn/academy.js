
(() => {
    const title = document.title;
    const cards = all(".card"), steps = all(".steps a"), pages = all('article[id^="konu-"]');
    const courses = ["Başlangıç","Temeller","Veri ve dosyalar","İleri teknikler","Web","Masaüstü ve oyun","Profesyonel projeler"];
    const ends = [12,27,42,54,69,81,cards.length];
    const chapter = i => ends.findIndex(end => i < end);
    const old = [1,4,13,17,24,29,34,36,39,43,66,55];
    const completed = new Set();
    const storageKey = i => "academy." + cards[i].hash;
    old.forEach((number,i) => {
        if (read("#ders-" + String(i+1).padStart(2,"0")) === "1") {
            store(storageKey(number-1), "1");
        }
    });
    cards.forEach((card,i) => {
        if (read(storageKey(i)) === "1") completed.add(i);
        if (i>=12) {
            card.querySelector(".pixel").replaceWith(cards[i%12].querySelector(".pixel").cloneNode(true));
        }
    });
    const firstMissing = () => cards.findIndex((_,i) => !completed.has(i));
    const allowed = i => completed.has(i) || firstMissing() === i;
    const chapters = find("#chapters");
    const select = element("select");
    select.setAttribute("aria-label","Bölüm seç");
    courses.forEach((name,i) => select.add(new Option((i+1) + ". " + name, i)));
    const info = element("span");
    chapters.append(select,info);
    function showChapter(i) {
        select.value = String(i);
        cards.forEach((card,n) => card.hidden = chapter(n)!==i);
        const start = ends[i-1] || 0;
        info.textContent = (start+1) + "–" + ends[i] + ". dersler";
    }
    select.onchange = () => showChapter(Number(select.value));
    showChapter(chapter(Math.max(0,firstMissing())));
    function progress() {
        find("#score").textContent = completed.size;
        find("#meter i").style.width = 100*completed.size/cards.length + "%";
        for (const [i,card] of cards.entries()) {
            const done = completed.has(i), locked = !allowed(i);
            for (const link of [card,steps[i]]) {
                link.classList.toggle("done",done);
                link.classList.toggle("locked",locked);
                link.setAttribute("aria-disabled", String(locked));
            }
            const badge = card.querySelector(".status");
            badge.textContent = done ? "✓" : "";
            badge.setAttribute("aria-label",done ? "Tamamlandı" : locked ? "Kilitli" : "Sıradaki ders");
        }
        const start = find("#start");
        start.href = cards[firstMissing()]?.hash || "#dersler";
        start.querySelector("span").textContent = completed.size===cards.length ?
            "Dersleri tekrarla" : completed.size ? "Devam et" : "Öğrenmeye başla";
    }

    // One topic question, predicted output, practice change, and two recall tasks.
    const bank = pages.map(page => {
        const content = page.querySelector("template").content;
        const text = selector => page.querySelector(selector).textContent;
        return {question:content.querySelector("strong").textContent,
            options:Array.from(content.querySelectorAll("span"),s=>s.textContent),
            explanation:text("p"), output:text(".result"), task:text(".task"),
            code:[...page.querySelectorAll(".code code")].at(-3).textContent,
            solution:text("details code")};
    });
    const intro = [
        {question:"Metin hangi işaretlerin arasına yazılır?", options:['" "',"()","{}"],explanation:"Çift tırnaklar metnin sınırını gösterir."},
        {question:"dene.rtk dosyasını terminalde hangi komut çalıştırır?",options:["retak dene.rtk","print dene","run.html"],explanation:"retak komutuna dosyanın adını verirsin."}
    ];
    function questions(i) {
        const item = bank[i];
        const results = [item.output];
        const altered = pages[i].querySelector("details .result")?.textContent;
        for (const candidate of [altered,...bank.slice(Math.max(0,i-3),i).map(q=>q.output),"Çıktı yok","Derleme hatası"]) {
            if (candidate && !results.includes(candidate)) results.push(candidate);
        }
        const src = item.code.split("\n"), solution = item.solution.split("\n");
        const n = solution.findIndex((line,k) => src[k]!==line);
        const choices = [solution[n].trim(),(src[n] || "Yeni satır yok").trim(),"# Bu satırı kaldır"];
        return [item,
            {question:"Örneğin beklenen sonucu hangisi?",options:results.slice(0,3),explanation:item.code},
            {question:item.task+" Örnek çözümde "+(n+1)+". satır nasıl başlar?",options:choices,explanation:item.solution},
            bank[i-1] || intro[0], bank[i-2] || intro[1]];
    }
    function exam(index) {
        const box = pages[index].querySelector(".quiz");
        box.replaceChildren(element("h3","Ders sınavı"),element("p","5 soru · Geçmek için en az 4 doğru · Sınırsız deneme"));
        const list = questions(index);
        const rows = list.map((item,k) => {
            const row = element("fieldset");
            row.append(element("legend",(k+1)+". "+item.question));
            const choices = item.options.map((text,i)=>({text,i}));
            for (let j=choices.length-1; j>0; j--) {
                const pick = Math.floor(Math.random()*(j+1));
                [choices[j],choices[pick]] = [choices[pick],choices[j]];
            }
            for (const option of choices) {
                const label = element("label");
                const radio = element("input");
                radio.type = "radio";
                radio.name = "q"+index+"-"+k;
                radio.value = option.i;
                label.append(radio,element("span",option.text));
                row.append(label);
            }
            box.append(row);
            return row;
        });
        const result = element("div");
        result.setAttribute("role","status");
        const submit = element("button","Sınavı bitir","btn primary");
        box.append(submit,result);
        submit.onclick = () => {
            const answers = rows.map(row=>row.querySelector(":checked"));
            if (answers.includes(null)) {
                result.textContent = "Tüm soruları yanıtla.";
                rows[answers.indexOf(null)].querySelector("input").focus();
                return;
            }
            const count = answers.filter(a=>a.value==="0").length;
            const pass = count>=4;
            const fresh = pass && !completed.has(index);
            rows.forEach((row,k)=>{
                row.disabled = true;
                const right = answers[k].value==="0";
                row.className = right ? "right" : "wrong";
                row.append(element("p",(right?"✓ Doğru":"Doğru cevap · "+list[k].options[0])+"\n"+list[k].explanation));
            });
            if (fresh) {
                completed.add(index);
                store(storageKey(index),"1");
                progress();
                paging(index);
            }
            const level = ends.includes(index+1);
            const message = pass ? (index===cards.length-1?"Akademiyi tamamladın!":level?"Bölüm tamamlandı!":"Dersi geçtin!"):"4 doğru gerekiyor. Tekrar deneyebilirsin.";
            result.replaceChildren(element("h3","%"+(20*count)+" · "+message));
            if (fresh) {
                const fox = find(".brand svg").cloneNode(true);
                fox.classList.add("prize");
                result.prepend(fox);
                result.className = level ? "level" : "win";
            }
            submit.textContent = "Tekrar dene";
            submit.onclick = () => {exam(index);box.scrollIntoView({block:"start"});};
            result.scrollIntoView({block:"nearest"});
        };
    }
    function paging(i) {
        const prev = find("#prev"), next = find("#next");
        const dest = firstMissing();
        prev.href = cards[i-1] && allowed(i-1) ? cards[i-1].hash : "#dersler";
        prev.textContent = prev.hash==="#dersler" ? "← Dersler" : "← Önceki ders";
        next.hidden = !completed.has(i);
        const target = dest>i ? dest : i+1;
        next.href = cards[target] && allowed(target) ? cards[target].hash : "#dersler";
        next.textContent = next.hash==="#dersler" ? "Tüm dersler →" : "Sonraki ders →";
    }

    const alert = element("div",undefined,"notice");
    alert.setAttribute("role","status");
    document.body.append(alert);
    let timer;
    function warn() {
        alert.textContent = "Önce "+(firstMissing()+1)+". dersin sınavını geç.";
        clearTimeout(timer);
        timer = setTimeout(()=>alert.textContent="",3500);
    }
    let position, last = -1;
    document.addEventListener("click",event=>{
        const link=event.target.closest("a");
        if (!link) return;
        if (link.classList.contains("locked")) {
            event.preventDefault();
            warn();
        } else if (link.classList.contains("card")) position=window.scrollY;
    });
    function navigate() {
        const legacy = /^#ders-(\d+)$/.exec(location.hash);
        if (legacy && old[Number(legacy[1])-1]) {
            location.replace(cards[old[Number(legacy[1])-1]-1].hash);
            return;
        }
        const i = cards.findIndex(c=>c.hash===location.hash);
        if (i>=0 && !allowed(i)) {
            warn();
            location.replace(cards[firstMissing()].hash);
            return;
        }
        const page = pages[i] || (["#kurulum","#editor"].includes(location.hash) ? find(location.hash) : null);
        document.title = page ? page.querySelector("h1,h2").textContent+" · Retak" : title;
        steps.forEach(step=>step.removeAttribute("aria-current"));
        if (i>=0) {
            steps[i].setAttribute("aria-current","page");
            const pane = find(".steps");
            pane.scrollTop = steps[i].offsetTop - pane.clientHeight/3;
            paging(i);
            if (!page.querySelector("fieldset")) exam(i);
            last=i;
        }
        if (page) {
            window.scrollTo(0,0);
            const h = page.querySelector("h1,h2");
            h.tabIndex = -1;
            h.focus({preventScroll:true});
        } else if (location.hash==="#dersler" && last>=0) {
            showChapter(chapter(last));
            cards[last].focus({preventScroll:true});
            if (position!==undefined && cards[last].offsetTop>=position &&
                cards[last].offsetTop<position+innerHeight) window.scrollTo(0,position);
            else cards[last].scrollIntoView({block:"center"});
        }
    }
    progress();
    addEventListener("hashchange",navigate);
    navigate();
})();
