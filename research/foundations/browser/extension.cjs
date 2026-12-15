const vscode = require('vscode')
const fs = require('node:fs')
const path = require('node:path')

exports.activate = async context => {
  const {root} = JSON.parse(fs.readFileSync(path.join(context.extensionPath, 'fixture.json')))
  const signal = name => fs.writeFileSync(path.join(root, name), '')
  const opened = new Promise(resolve => {
    const listener = vscode.window.onDidOpenTerminal(tab => {
      listener.dispose()
      resolve(tab)
    })
  })
  await vscode.commands.executeCommand('workbench.action.terminal.new')
  const terminal = await opened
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
