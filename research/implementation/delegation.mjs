// [LAW:effects-at-boundaries] Ask only the installed public entry, using supplied facts.
import {readFileSync} from 'node:fs'
import {snapshot, createSession, planProgress, planPreview, planText, planMouse} from 'terminal-capabilities'

const rows = JSON.parse(readFileSync(0, 'utf8'))
const results = rows.map(({job, target}) => {
  const view = snapshot(target)
  if (job === 'span') {
    return Object.fromEntries(['hyperlink', 'colour', 'underline.curly', 'underline.colour'].map(op => {
      const {advice, parser, discarded} = view.explain(op)
      return [op, {action: advice.action, support: advice.support, reasons: advice.reasons, parser, discarded}]
    }))
  }
  if (job === 'text') {
    return {prose: planText(view.input, 'diagnosis').action, italic: view.check('italic').action,
      link: view.check('hyperlink').action, preview: planPreview(view.input, []).action,
      progress: planProgress(view.input).action}
  }
  if (job !== 'keyboard') throw new Error('Unknown comparison')
  const session = createSession(target)
  try {
    const mouse = planMouse(session.snapshot(), {mode: 1002, encoding: 'sgr', coordinates: 'cell'})
    return {raw: view.check('input.raw').action, mouse: mouse.action, keyboard: mouse.keyboardFallback.kind}
  } finally {
    session.close()
  }
})
process.stdout.write(JSON.stringify(results))
