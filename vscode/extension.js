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
    if (!doc || doc.languageId !== "retak" || doc.uri.scheme !== "file") {
        return vscode.window.showWarningMessage("Önce .rtk dosyanızı diske kaydedin.");
    }
    if (doc.isDirty && !(await doc.save())) return;

    const file = doc.uri.fsPath;
    const installed = path.join(os.homedir(), ".local", "bin", "retak");
    const exe = fs.existsSync(installed) ? installed : "retak";
    // ProcessExecution passes each argument separately, including paths with spaces.
    const process = new vscode.ProcessExecution(exe, [command, file], {cwd: path.dirname(file)});
    const scope = vscode.workspace.getWorkspaceFolder(doc.uri) || vscode.TaskScope.Workspace;
    const task = new vscode.Task(
        {type: "retak", command, file}, scope, command, "Retak", process, ["$retak"]
    );
    task.presentationOptions = {reveal: vscode.TaskRevealKind.Always, clear: true};
    return vscode.tasks.executeTask(task);
}

exports.activate = context => {
    for (const action of ["run", "check"]) {
        context.subscriptions.push(vscode.commands.registerCommand(
            "retak." + action, uri => launch(action, uri)
        ));
    }
};
