import assert from 'node:assert/strict'
import {parse} from 'acorn'

// [LAW:verifiable-goals] A fresh browser can miss lazy imports and reads hidden by try/catch.
function literal(node) {
  switch (node?.type) {
    case 'Literal': return true
    case 'ArrayExpression': return node.elements.every(literal)
    case 'ObjectExpression': return node.properties.every(p =>
      p.type === 'Property' && p.kind === 'init' && !p.computed && literal(p.value))
    default: return false
  }
}

function inspect(node) {
  if (!node || typeof node !== 'object') return
  assert.notEqual(node.type, 'ImportExpression', 'Dynamic import in shipped graph')
  assert.ok(node.type !== 'Identifier' || node.name !== 'require', 'CommonJS in shipped graph')
  for (const child of Object.values(node)) inspect(child)
}

export function dependencies(source) {
  const tree = parse(source, {sourceType: 'module', ecmaVersion: 2022})
  inspect(tree)
  const imports = []
  for (const statement of tree.body) {
    const node = statement.type === 'ExportNamedDeclaration' ? statement.declaration : statement
    if (statement.source) {
      const name = statement.source.value
      assert.match(name, /^\.\/[\w-]+\.js$/, 'Only sibling ESM imports may ship')
      imports.push(name.slice(2))
    }
    if (!node || ['FunctionDeclaration', 'ImportDeclaration', 'ExportAllDeclaration'].includes(node.type)) continue
    assert.ok(node.type === 'VariableDeclaration' && node.kind === 'const' &&
      node.declarations.every(d => d.id.type === 'Identifier' && literal(d.init)),
    'Executable statement at module scope')
  }
  return imports
}
