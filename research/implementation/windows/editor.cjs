// M13.8. The local UI observer can rendezvous with either child on the shared drive.
const vscode = require('vscode')
const fs = require('node:fs')
const {root, authority, command, args} = require('./settings.json')

exports.activate = async context => {
  const {window, env, workspace, commands} = vscode
  const folder = workspace.workspaceFolders?.[0]?.uri
  const remoteName = env.remoteName === undefined ? null : env.remoteName === 'wsl' ? 'wsl' : 'other'
  const report = {
    version: vscode.version, desktop: env.uiKind === vscode.UIKind.Desktop, remoteName,
    authority: authority === null ? remoteName === null && !folder :
      remoteName === 'wsl' && folder?.scheme === 'vscode-remote' &&
      folder.authority.toLowerCase() === authority.toLowerCase(),
    processMatched: false, active: false, count: 0, closed: false, exit: null
  }
  // [LAW:effects-at-boundaries] Retain the outcomes alone. The PID and workspace stay private.
  const save = stage => {
    report.stage = stage
    fs.writeFileSync(root + '/editor.tmp', JSON.stringify(report))
    fs.renameSync(root + '/editor.tmp', root + '/editor.json')
  }
  if (!report.desktop || !report.authority) return save('wrong-workspace')
  save('creating')
  const terminal = window.createTerminal({
    name: 'Study', shellPath: command, shellArgs: args, cwd: folder ?? root,
    location: vscode.TerminalLocation.Editor, isTransient: true
  })
  context.subscriptions.push(window.onDidCloseTerminal(t => {
    if (terminal !== t) return
    report.closed = true
    report.exit = t.exitStatus?.code ?? null
    save('closed')
    void commands.executeCommand('workbench.action.closeWindow')
  }))
  terminal.show()
  // [LAW:verifiable-goals] Compare a live extension process handle to the guest's own observation.
  const pid = await terminal.processId
  const deadline = Date.now() + 30000
  while (!report.closed && Date.now() < deadline) {
    report.count = window.terminals.length
    report.active = window.activeTerminal === terminal
    if (report.active && report.count === 1 && fs.existsSync(root + '/child.pid')) {
      const child = fs.readFileSync(root + '/child.pid', 'ascii')
      if (child) {
        report.processMatched = Number(child) === pid
        if (!report.processMatched) return save('wrong-child')
        save('paired')
        const focus = setInterval(() => {
          if (!report.closed && !fs.existsSync(root + '/second')) return
          clearInterval(focus)
          if (!report.closed) {
            terminal.show(false)
            report.refocus = true
            save('refocused')
          }
        }, 75)
        return
      }
    }
    await new Promise(resolve => setTimeout(resolve, 50))
  }
  if (!report.closed) save('pairing-timeout')
}
