// One isolated interpreter per run. Source is data, never Python/JavaScript code.
importScripts("pyodide.js");
onmessage = async ({data}) => {
    try {
        const py = await loadPyodide({indexURL: new URL(".", location.href).href});
        const archive = await fetch("compiler.zip");
        if (!archive.ok) throw Error("Retak paketi yüklenemedi");
        py.unpackArchive(await archive.arrayBuffer(), "zip");
        if (Object.values(data.files).some(src => src.includes("sqlite"))) await py.loadPackage("sqlite3");
        py.globals.set("payload", JSON.stringify(data));
        postMessage({ready:true});
        const result = py.runPython("from interpreter import run\nrun(payload)");
        postMessage(JSON.parse(result));
    } catch (error) {
        postMessage({error:String(error)});
    }
};
