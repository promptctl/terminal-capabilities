// A development extension confined to the scratch Pseudoterminal and two scratch documents.
const {window, workspace, EventEmitter, Uri, TerminalLink, version} = require('vscode')
const fs = require('node:fs')
const {root} = require('./settings.json')

exports.activate = async context => {
  const report = {version, events: [], offers: [], closed: 0, ack: 0}
  const save = () => {
    fs.writeFileSync(root+'/state.tmp', JSON.stringify(report))
    fs.renameSync(root+'/state.tmp', root+'/state')
  }
  const anchor = await workspace.openTextDocument(Uri.file(root+'/anchor.txt'))
  const destination = Uri.file(root+'/probe.txt')
  let terminal, provider, epoch = 0
  const event = value => {
    report.events.push(value)
    save()
  }
  // [LAW:effects-at-boundaries] Observe the file the editor chose independently of any extension offer.
  context.subscriptions.push(window.onDidChangeActiveTextEditor(editor => {
    if (!editor || editor.document === anchor) return
    event({kind: 'editor', target: editor.document.uri.toString() === destination.toString() ? 'probe' : 'other'})
  }))
  await window.showTextDocument(anchor, {preview: false})
  const open = () => {
    const write = new EventEmitter()
    const label = '\x1b]8;;'+destination.toString()+'\x1b\\there\x1b]8;;\x1b\\'
    const size = dimensions => {
      if (dimensions) report.grid = [dimensions.columns, dimensions.rows]
      save()
    }
    const pty = {
      onDidWrite: write.event, setDimensions: size,
      open(dimensions) {
        size(dimensions)
        write.fire('['+label+'] BOTH\r\n[there] PLUGIN\r\n['+label+'] TARGET\r\n[there] EMPTY\r\n')
        report.opened = ++epoch
        save()
      },
      close() {
        write.dispose()
        report.closed++
        save()
      }
    }
    terminal = window.createTerminal({name: 'Study', isTransient: true, pty})
    terminal.show()
  }
  function install(name, registration) {
    provider?.dispose()
    const surface = terminal
    // [LAW:verifiable-goals] The offered object identifies its source row independently of the click.
    const offered = new WeakMap()
    provider = window.registerTerminalLinkProvider({
      provideTerminalLinks({line, terminal}) {
        if (terminal !== surface || !['[there] BOTH','[there] PLUGIN'].includes(line.trimEnd())) return []
        const row = line.trimEnd().endsWith('BOTH') ? 1 : 2
        const link = new TerminalLink(1, 5, 'Study '+name)
        offered.set(link, row)
        report.offers.push({name, registration, row})
        save()
        return [link]
      },
      handleTerminalLink(link) {
        event({kind: 'callback', provider: name, registration, uri: 'action-'+name,
          row: offered.get(link) ?? null, start: link.startIndex+1, end: link.startIndex+link.length})
      }
    })
  }
  // [LAW:no-ambient-temporal-coupling] Acknowledge each command after its side effects complete.
  let busy = false
  const timer = setInterval(async () => {
    if (busy || !fs.existsSync(root+'/command')) return
    busy = true
    try {
      const task = JSON.parse(fs.readFileSync(root+'/command','utf8'))
      fs.unlinkSync(root+'/command')
      if (task.kind === 'open') open()
      if (task.kind === 'install') install(task.name, task.registration)
      if (task.kind === 'arm') {
        if (window.activeTextEditor?.document !== anchor) await window.showTextDocument(anchor, {preview: false})
        report.armed = window.activeTextEditor?.document === anchor
        terminal.show()
        report.active = window.activeTerminal === terminal && window.terminals.length === 1
      }
      if (task.kind === 'close') {
        provider?.dispose()
        terminal.dispose()
      }
      report.ack = task.id
    } catch (err) {
      report.failure = err.name
    } finally {
      busy = false
      save()
    }
  }, 20)
  context.subscriptions.push({dispose: () => { clearInterval(timer); provider?.dispose(); terminal?.dispose() }})
  save()
}
