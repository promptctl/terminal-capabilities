// A local development extension in one empty profile. No navigation or external provider.
const vscode = require('vscode')
const fs = require('node:fs')
const {root, python, child, order} = require('./settings.json')

exports.activate = async context => {
  const {window} = vscode
  const report = {
    version: vscode.version, desktop: vscode.env.uiKind === vscode.UIKind.Desktop,
    remote: Boolean(vscode.env.remoteName), callbacks: [], offers: [], closed: false
  }
  const save = () => {
    fs.writeFileSync(root + '/report.tmp', JSON.stringify(report))
    fs.renameSync(root + '/report.tmp', root + '/report.json')
  }
  save()
  const term = window.createTerminal({
    name: 'Study', shellPath: python, shellArgs: ['-IB', child, root], cwd: root,
    isTransient: true
  })
  // [LAW:verifiable-goals] Record the accepting handler itself, even after its registration was replaced.
  function install(name) {
    report.provider = name
    return window.registerTerminalLinkProvider({
      provideTerminalLinks({line, terminal}) {
        if (terminal !== term || line.trimEnd() !== '[there] PROVIDER') return []
        report.offers.push(name)
        save()
        return [new vscode.TerminalLink(1, 5, 'Local ' + name)]
      },
      handleTerminalLink(link) {
        report.callbacks.push({name, start: link.startIndex, length: link.length})
        save()
      }
    })
  }
  let provider = install(order[0])
  // [LAW:effects-at-boundaries] Only the test terminal is eligible for control messages.
  const timer = setInterval(async () => {
    if (!fs.existsSync(root + '/command')) return
    const action = fs.readFileSync(root + '/command', 'utf8')
    fs.unlinkSync(root + '/command')
    if (action === 'replace') {
      provider.dispose()
      provider = install(order[1])
    }
    if (action === 'dispose') {
      provider.dispose()
      report.provider = null
    }
    if (action === 'resize') await vscode.commands.executeCommand('workbench.action.toggleSidebarVisibility')
    report.active = window.activeTerminal === term
    report.count = window.terminals.length
    report.ack = action
    save()
  }, 50)
  context.subscriptions.push(window.onDidCloseTerminal(t => {
    if (t !== term) return
    clearInterval(timer)
    provider.dispose()
    report.closed = true
    report.exit = t.exitStatus?.code
    save()
  }))
  term.show()
  report.pid = await term.processId
  save()
}
