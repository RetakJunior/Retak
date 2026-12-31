"use strict";
const vscode = require("vscode");
const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");

async function launch(command, resource) {
    if (!vscode.workspace.isTrusted) return;
    const doc = resource instanceof vscode.Uri
        ? await vscode.workspace.openTextDocument(resource)
        : vscode.window.activeTextEditor?.document;
    if (!doc || !["retak", "retak-style", "retak-browser"].includes(doc.languageId) || doc.uri.scheme !== "file") {
        return vscode.window.showWarningMessage("Önce bir Retak dosyası açın.");
    }
    if (doc.isDirty && !(await doc.save())) return;

    const preview = command === "preview";
    const file = preview ? doc.uri.fsPath.replace(/\.(rtks|rtkjs)$/, ".rtk") : doc.uri.fsPath;
    if (preview && !fs.existsSync(file)) {
        return vscode.window.showWarningMessage("Web giriş dosyası bulunamadı: " + file);
    }
    if (preview) {
        for (const running of vscode.tasks.taskExecutions) {
            const def = running.task.definition;
            if (def.type === "retak" && def.command === command && def.file === file) {
                return vscode.window.showInformationMessage("Önizleme zaten çalışıyor. Adres Retak terminalinde.");
            }
        }
    }
    const args = command === "test" ? ["test", vscode.workspace.getWorkspaceFolder(doc.uri)?.uri.fsPath || path.dirname(file)] : preview ? ["web", "dev", file, "--open"] : [command, file];
    const installed = path.join(os.homedir(), ".local", "bin", "retak");
    const exe = fs.existsSync(installed) ? installed : "retak";
    // ProcessExecution passes each argument separately, including paths with spaces.
    const process = new vscode.ProcessExecution(exe, args, {cwd: path.dirname(file)});
    const scope = vscode.workspace.getWorkspaceFolder(doc.uri) || vscode.TaskScope.Workspace;
    const task = new vscode.Task(
        {type: "retak", command, file}, scope, command, "Retak", process, ["$retak"]
    );
    task.presentationOptions = {reveal: vscode.TaskRevealKind.Always, clear: true};
    return vscode.tasks.executeTask(task);
}

exports.activate = context => {
    for (const action of ["run", "check", "preview", "test"]) {
        context.subscriptions.push(vscode.commands.registerCommand(
            "retak." + action, uri => launch(action, uri)
        ));
    }
};
