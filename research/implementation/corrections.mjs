// [LAW:effects-at-boundaries] Only public calls on the installed archive participate in M28.4.
import {readFileSync} from 'node:fs'
import {snapshot, createSession, planMouse, planPreview, planProgress} from 'terminal-capabilities'

function rejects(attempt) {
  try { attempt() }
  catch (error) {
    if (error instanceof TypeError) return true
    throw error
  }
  return false
}

function observe(view, target, op, alternative) {
  const report = view.explain(op)
  const direct = view.check(alternative)
  const result = {report, direct, same: report.advice === view.check(op)}
  if (alternative === 'text') {
    result.progress = planProgress(view.input).action
    result.preview = planPreview(view.input, []).action
  }
  if (alternative === 'input.line') {
    // [LAW:verifiable-goals] A new session gets the revised declarations, independently of correctFor.
    const session = createSession(target)
    try {
      const picker = planMouse(session.snapshot(), {mode: 1002, encoding: 'sgr', coordinates: 'cell'})
      result.picker = picker.keyboardFallback
    } finally {
      session.close()
    }
  }
  return result
}

function trial({target, op, index, skip, challenges}) {
  const {observations} = target
  const claim = observations[index]
  const first = snapshot(target)
  const before = observe(first, target, op, claim.operation)
  const saved = JSON.stringify(before.report)
  const refused = Object.fromEntries(Object.entries(challenges).map(([name, i]) => {
    const other = {...observations[i], when: 'before', kind: 'support', value: false}
    return [name, {index: i, rejected: rejects(() => first.correctFor(op, i, other))}]
  }))
  const replacement = {...claim, value: false}
  const revised = first.correctFor(op, index, replacement)
  const updated = {...target, observations: observations.with(index, replacement)}
  const after = observe(revised, updated, op, claim.operation)
  const result = {before, after, refused, stable: saved === JSON.stringify(first.explain(op)),
    original: after.report.original === before.report.advice,
    immutable: rejects(() => { before.report.evidence[index].value = false })}
  if (skip) {
    const direct = snapshot({...target, observations: skip})
    result.skipped = {report: direct.explain(op), refused: rejects(() => direct.correctFor(op, index, replacement))}
  }
  return result
}

process.stdout.write(JSON.stringify(JSON.parse(readFileSync(0, 'utf8')).map(trial)))
