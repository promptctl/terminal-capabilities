import {readFileSync} from 'node:fs'

export function record(path) {
  return JSON.parse(readFileSync(new URL('../research/' + path, import.meta.url), 'utf8'))
}
