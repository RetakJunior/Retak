
(() => {
    const editor = find("#source"), paint = find("#paint"), files = find("#files");
    const entry = find("#entry"), output = find("#console"), frame = find("#preview");
    const run = find("#run-code"), stop = find("#stop-code"), hints = find("#suggestions");
    const initial = {"dene.rtk":'for (i = 1, i++, i =< 5) {\n    print("Merhaba", i)\n}'};
    let project, base, key, worker, timer;
    const words = "print for if else while def return import web.open list int str bool len range append assert True False".split(" ");
    function paintCode() {
        const tokens = /#[^\n]*|"[^"\n]*"|'[^'\n]*'|\b(?:def|class|for|if|else|while|return|in|as|import|assert|not|and|or|break|continue|True|False)\b|\b\d+\b|[\p{L}_][\p{L}_\d]*(?=\()/gu;
        let pos=0;
        paint.replaceChildren();
        for (const m of editor.value.matchAll(tokens)) {
            const color = m[0][0]==="#" ? "comment" : /^['"]/.test(m[0]) ? "string" :
                /^\d/.test(m[0]) ? "number" : "keyword";
            paint.append(editor.value.slice(pos,m.index),element("span",m[0],color));
            pos=m.index+m[0].length;
        }
        paint.append(editor.value.slice(pos)+"\n");
        paint.scrollTo(editor.scrollLeft,editor.scrollTop);
    }
    function save() {
        project.files[files.value] = editor.value;
        project.entry = entry.value;
        project.args = find("#args").value.trim().split(/\s+/).filter(Boolean);
        if (!store(key,JSON.stringify(project))) find("#saved").textContent="Tarayıcı kayıt kapalı. Çalışmanı indir.";
    }
    function switchFile() {
        editor.value=project.files[files.value];
        hints.replaceChildren();
        paintCode();
    }
    function load(data) {
        project = data;
        for (const select of [files,entry]) {
            select.replaceChildren();
            for (const name of Object.keys(project.files)) select.add(new Option(name,name));
            select.value=project.entry;
        }
        find("#args").value = (project.args || []).join(" ");
        switchFile();
        output.textContent="Çalıştırmaya hazır.";
        frame.hidden=true;
    }
    function open(lesson) {
        base=lesson?{}:{...initial};
        if (lesson) {
            for (const el of lesson.querySelectorAll(".code")) {
                const name=el.querySelector("span").textContent;
                if (name.endsWith(".rtk")) base[name]=el.querySelector("code").textContent;
            }
        }
        key="draft."+(lesson?.id || "free");
        find("#close-editor").href=lesson?"#"+lesson.id:"#dersler";
        find("#close-editor").textContent=lesson?"Derse dön →":"Derslere dön →";
        let draft;
        try { draft=JSON.parse(read(key)); } catch {}
        load(draft || {files:{...base},entry:"dene.rtk"});
    }
    open();
    for (const button of all(".open-editor")) button.onclick=()=>{
        open(button.closest("article"));
        location.hash="editor";
    };
    find("nav a[href='#editor']").addEventListener("click",()=>{finish();open();});
    files.onchange=switchFile;
    entry.onchange=save;
    find("#args").oninput=save;
    find("#add-file").onclick=()=>{
        const name=prompt("Yeni modül adı","hesap.rtk")?.trim();
        if (!name) return;
        if (!/^[\p{L}_][\p{L}\d_]*\.rtk$/u.test(name) || name in project.files || files.length>=20) {
            output.textContent="En fazla 20 dosya. Benzersiz bir modül adı gir, örneğin toplam.rtk.";
            return;
        }
        project.files[name]="";
        for (const select of [files,entry]) select.add(new Option(name,name));
        files.value=name;
        switchFile();
        save();
        editor.focus();
    };
    find("#reset").onclick=()=>{
        if (confirm("Bu çalışma alanının tüm dosyaları ilk haline dönsün mü?")) {
            finish();
            load({files:{...base},entry:"dene.rtk"});
            save();
        }
    };
    find("#download").onclick=()=>{
        const link=element("a");
        link.href=URL.createObjectURL(new Blob([editor.value],{type:"text/plain"}));
        link.download=files.value;
        link.click();
        setTimeout(()=>URL.revokeObjectURL(link.href),5000);
    };
    editor.onscroll=()=>paint.scrollTo(editor.scrollLeft,editor.scrollTop);
    editor.oninput=()=>{
        paintCode();
        save();
        hints.replaceChildren();
        const end=editor.selectionStart;
        const prefix=editor.value.slice(0,end).match(/[a-zA-Z_.]+$/)?.[0];
        if (!prefix) return;
        for (const word of words.filter(w=>w.startsWith(prefix)&&w!==prefix).slice(0,4)) {
            const button=element("button",word);
            button.onclick=()=>{
                editor.setRangeText(word,end-prefix.length,end,"end");
                editor.focus();
                editor.oninput();
            };
            hints.append(button);
        }
    };
    editor.onkeydown=event=>{
        if (event.key==="Tab" && !event.shiftKey && hints.firstChild) {
            event.preventDefault();
            hints.firstChild.click();
        }
        if ((event.ctrlKey || event.metaKey) && event.key==="Enter") run.click();
        if (event.key==="Escape") hints.replaceChildren();
    };
    function finish(message) {
        clearTimeout(timer);
        worker?.terminate();
        worker=null;
        run.disabled=false;
        stop.disabled=true;
        if (message) output.textContent=message;
    }
    stop.onclick=()=>finish("Durduruldu.");
    window.addEventListener("hashchange",()=>{if (location.hash!=="#editor") finish();});
    run.onclick=()=>{
        save();
        frame.hidden=true;
        if (location.protocol==="file:") {
            return finish("Editör için siteyi localhost üzerinden aç. Klasörde python3 -m http.server 8000 --bind 127.0.0.1 çalıştır.");
        }
        run.disabled=true;
        stop.disabled=false;
        output.textContent="Retak yükleniyor…";
        worker=new Worker("worker.js");
        timer=setTimeout(()=>finish("Paket yüklenemedi. Bağlantını kontrol et."),60000);
        worker.onerror=e=>finish(e.message || "Editör yüklenemedi.");
        worker.onmessage=({data})=>{
            if (data.ready) {
                clearTimeout(timer);
                timer=setTimeout(()=>finish("5 saniyelik çalışma sınırı aşıldı."),5000);
                output.textContent="Çalışıyor…";
                return;
            }
            if (data.web) {
                frame.srcdoc='<meta http-equiv="Content-Security-Policy" content="default-src \'none\'; style-src \'unsafe-inline\'; base-uri \'none\'; form-action \'none\'">'+data.output;
                frame.hidden=false;
            }
            finish(data.error || data.output || "Bitti. Çıktı yok.");
        };
        worker.postMessage(project);
    };
})();
