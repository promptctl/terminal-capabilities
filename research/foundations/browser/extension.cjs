const vscode = require('vscode')
const fs = require('node:fs')
const path = require('node:path')

exports.activate = context => {
  const {python, guest, root} = JSON.parse(fs.readFileSync(path.join(context.extensionPath, 'fixture.json')))
  const signal = name => fs.writeFileSync(path.join(root, name), '')
  const terminal = vscode.window.createTerminal({name: 'Observation', shellPath: python,
    shellArgs: ['-I', guest, root], cwd: root})
  const close = vscode.window.onDidCloseTerminal(async closed => {
    if (closed !== terminal) return
    signal('closed')
    await vscode.commands.executeCommand('workbench.action.quit')
  })
  const watch = fs.watch(root, async (_, change) => {
    if (change !== 'resize' || !fs.existsSync(path.join(root, 'resize'))) return
    watch.close()
    await vscode.commands.executeCommand('workbench.action.toggleSidebarVisibility')
    signal('resized')
  })
  context.subscriptions.push(close, terminal, {dispose: () => watch.close()})
  terminal.show()
  signal('opened')
}
