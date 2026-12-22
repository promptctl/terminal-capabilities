import {selective, shapes, type RoutedStyle} from './operations.js'
import type {Product} from './versions.js'

// [LAW:types-are-the-program] Each rule describes one property with its own provenance.
export type Citation = Readonly<{finding: string; question: string; method: string; evidence: string}>
export type Feature = RoutedStyle | 'osc8.dashed' | 'osc8.parser' | 'osc8.cells' | 'osc8.activation' | 'passthrough.option'
  | 'hyperlinks.registered' | 'description.hls' | 'hls.compiled' | 'passthrough.delivery' | 'native.delivery'
export type Conditions = Readonly<{
  binary?: string
  profile?: string
  platform?: 'openbsd' | 'ncurses>5.8' | 'other'
  setting?: 'unsupported' | 'off' | 'on'
  request?: 'default' | 'hyperlinks'
  featureActive?: boolean
}>
// [LAW:domain-language] Evidence names are provenance. Effects describe what happened to the operation.
export const lineEffects = {
  'hidden-retains-colour': ['underline.reset', true],
  'italic-to-inverse': ['italic', false],
  'stored-white': ['underline.colour.reset', false],
  'line-rgb-rewritten': ['underline.colour', false],
  'foreground-and-line-reset': ['underline.colour', false],
  'single-underline': ['underline.double', false],
  'single-underline-and-inverse': ['underline.curly', false]
} as const
export type Rule = Readonly<{
  id: string
  product: Product
  version: string
  feature: Feature
  supported: boolean
  citation: Citation
  effect?: keyof typeof lineEffects
  conditions?: Conditions
}>

// [LAW:one-source-of-truth] Client and profile identify the same tmux build.
export const profileBinary = '39a70e227bf2bfc47211f356d86149b6e50ec4b7a506c031e23f39d3972548b0'
// [LAW:one-source-of-truth] E09 and E28b bind release, commit, parser and executable.
export const alacritty = [
  ['0.10.1', '2844606', false, 'c8759bac3b5a51753e34ac94a1858f8e25c2b875a4f0e163c59266d1ba5167c0'],
  ['0.11.0', '8dbaa0b', true, '74ed82887d335d4cf81f1e1bbffa2078beb605fbc81c15e65c9e9bc27e26348d']
] as const

// [LAW:one-source-of-truth] Only the four-way grid comparison varied the gate with the native route.
export function nativeProfile(version: string | undefined) {
  return version === '3.8a' ? 'M02.3' : 'M07.4'
}

// [LAW:one-source-of-truth] Registration and client lookup use the same comparison identity.
export const methods = {shape: 'M03.3', tint: 'M03.4', span: 'M03.5', nested: 'M03.6'} as const

// [LAW:verifiable-goals] test/catalogue.test.mjs checks these points against E09 and the installed records.
export function published(): Rule[] {
  const rules: Rule[] = []
  function source(evidence: string, method: string): Citation {
    return {finding: evidence === 'E09' ? 'F07' : 'F33', question: 'Q07.1', method, evidence}
  }
  const lines = {question: 'Q03.1', method: methods.shape, finding: 'F95', evidence: 'E100'}
  for (const shape of shapes) add('xterm.js', '6.0.0', shape, true, lines)
  const tint = {question: 'Q03.1', method: methods.tint, finding: 'F96', evidence: 'E102'}
  // [LAW:domain-language] Reset means resuming foreground inheritance. SGR 59 stored RGB white.
  add('xterm.js', '6.0.0', 'underline.colour', true, tint)
  effect('xterm.js', '6.0.0', 'stored-white', tint)
  effect('xterm.js', '6.0.0', 'hidden-retains-colour', tint)
  const screen = {profile: 'E04'}
  add('screen', '4.00.03', 'underline.single', true, lines, screen)
  effect('screen', '4.00.03', 'single-underline', lines, screen)
  effect('screen', '4.00.03', 'single-underline-and-inverse', lines, screen)
  effect('screen', '4.00.03', 'foreground-and-line-reset', tint, screen)
  add('screen', '4.00.03', 'underline.reset', true, tint, screen)
  function effect(product: Product, version: string, effect: keyof typeof lineEffects, citation: Citation,
    conditions: Conditions = {}, suffix = '') {
    const [feature, supported] = lineEffects[effect]
    add(product, version, feature, supported, citation, conditions, suffix, effect)
  }
  // [LAW:domain-language] A linked line's appearance is an independent property of the receiver.
  const span = {question: 'Q03.1', method: methods.span, finding: 'F97', evidence: 'E104'}
  add('xterm.js', '6.0.0', 'osc8.parser', true, span)
  add('xterm.js', '6.0.0', 'osc8.dashed', true, span)
  add('xterm.js', '6.0.0', 'style.reset', true, span)
  add('screen', '4.00.03', 'style.reset', true, span, screen)
  add('screen', '4.00.03', 'colour.basic', true, span, screen)
  // Palette index 226 emerged as 11. Basic yellow survived.
  add('screen', '4.00.03', 'colour.indexed', false, span, screen)
  const nested = {question: 'Q03.1', method: methods.nested, finding: 'F112', evidence: 'E147'}
  // [LAW:verifiable-goals] E147. A dropped onset leaves no evidence about the selective reset.
  for (const op of selective()) {
    add('xterm.js', '6.0.0', op, true, nested)
    if (op !== 'overline.reset') {
      add('tmux', '3.8a', op, op !== 'overline', nested, {binary: profileBinary, profile: nested.method})
    }
    if (op === 'italic') effect('screen', '4.00.03', 'italic-to-inverse', nested, screen)
    else if (op !== 'italic.reset' && op !== 'strike.reset' && op !== 'overline.reset') {
      add('screen', '4.00.03', op, op !== 'strike' && op !== 'overline', nested, screen)
    }
  }
  const tags = source('E09', 'M07.1')
  const cells = source('E28b', 'M07.3')
  const wrapped = source('E28', 'M07.2')
  const native = source('E28c', 'M07.4')
  function add(product: Product, version: string, feature: Feature, supported: boolean,
    citation: Citation, conditions: Conditions = {}, suffix = '', effect?: Rule['effect']) {
    rules.push({id: [product, version, feature, suffix].filter(Boolean).join('/'),
      product, version, feature, supported, citation, conditions, ...(effect && {effect})})
  }
  for (const [version, , parser, binary] of alacritty) {
    add('alacritty', version, 'osc8.parser', parser, tags)
    add('alacritty', version, 'osc8.cells', parser, cells, {binary, profile: 'M07.3'})
  }
  // [LAW:domain-language] Both E23 widgets exposed the URI with policy enabled. No activation claim.
  for (const version of ['0.76.0', '0.84.0']) {
    add('vte', version, 'osc8.parser', true,
      {question: 'Q07.1', method: 'M07.5b', finding: 'F86', evidence: 'E85c'})
  }
  add('tmux', '3.2a', 'passthrough.option', false, tags)
  add('tmux', '3.3', 'passthrough.option', true, tags)
  add('tmux', '3.3a', 'hyperlinks.registered', false, tags)
  add('tmux', '3.4', 'hyperlinks.registered', true, tags)
  // tmux 3.4 tty-features.c includes the Hls entry on OpenBSD or ncurses > 5.8.
  for (const platform of ['openbsd', 'ncurses>5.8', 'other'] as const) {
    add('tmux', '3.4', 'hls.compiled', platform !== 'other', tags, {platform}, platform)
  }
  for (const [version, binary] of [
    ['3.2a', '257746bd0a6d314d8fe03537b20b391efeef3adb1dc411ec64c86b842a13c382'],
    ['3.3', 'f1f2d976014ee0c8f823801cec048952a0e9b5dc46f6aa4c92d80f283ed9dbe8'],
    ['3.8a', profileBinary]
  ] as const) {
    if (nativeProfile(version) === 'M02.3') {
      // [LAW:domain-language] An effective client feature affects repaint, independently of OSC 8.
      for (const featureActive of [false, true]) for (const shape of shapes) {
        add('tmux', version, shape, shape === 'underline.single' || featureActive, lines,
          {binary, profile: lines.method, featureActive}, String(featureActive))
      }
      // [LAW:one-source-of-truth] Both descriptions of this client use the same feature comparisons.
      for (const featureActive of [false, true]) {
        const conditions = {binary, profile: tint.method, featureActive}
        add('tmux', version, 'underline.reset', true, tint, conditions, String(featureActive))
        if (featureActive) {
          effect('tmux', version, 'line-rgb-rewritten', tint, conditions, 'true')
          add('tmux', version, 'underline.colour.reset', true, tint, conditions)
        } else add('tmux', version, 'underline.colour', false, tint, conditions, 'false')
      }
      // [LAW:verifiable-goals] The same foreground and reset survived both usstyle settings.
      for (const op of ['colour.basic', 'colour.indexed', 'style.reset'] as const) {
        add('tmux', version, op, true, span, {binary, profile: span.method})
      }
      const grid = {question: 'Q02.1', method: 'M02.3', finding: 'F87', evidence: 'E86b'}
      for (const setting of ['off', 'on'] as const) for (const featureActive of [false, true]) {
        add('tmux', version, 'native.delivery', featureActive, grid,
          {profile: nativeProfile(version), binary, setting, featureActive, request: featureActive ? 'hyperlinks' : 'default'},
          setting + '/' + featureActive)
      }
    }
    const profile = {binary, profile: 'M07.2'}
    add('tmux', version, 'description.hls', false, wrapped, profile)
    const settings = version === '3.2a' ? ['unsupported'] as const : ['on', 'off'] as const
    for (const setting of settings) {
      add('tmux', version, 'passthrough.delivery', setting !== 'off', wrapped, {...profile, setting}, setting)
    }
  }
  for (const [version, binary] of [
    ['3.3a', '81a5b3236458257d6338ac1d69bb6202e719f83c30239e1056db1ff5b498c3e4'],
    ['3.4', '80f890e82e297ac51a6571a7e2922de7abcffc1ec3a82512328cfab8dfbfc0dd']
  ] as const) {
    // The 3.3a explicit request failed its control. Only the default arm is usable.
    for (const featureActive of version === '3.4' ? [false, true] : [false]) {
      add('tmux', version, 'native.delivery', featureActive, native,
        {binary, profile: nativeProfile(version), featureActive, request: featureActive ? 'hyperlinks' : 'default'}, String(featureActive))
    }
  }
  return rules
}
