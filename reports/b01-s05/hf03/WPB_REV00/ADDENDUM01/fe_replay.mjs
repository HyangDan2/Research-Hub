import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import { resolve } from 'node:path';
import vm from 'node:vm';

const [frontend, frames] = process.argv.slice(2).map((path) => resolve(path));
const load = createRequire(resolve(frontend, 'hd2ai-beta/package.json'));
const ts = load('typescript');
const source = readFileSync(resolve(frontend, 'hd2ai-shared/agentClient.ts'), 'utf8');
const code = ts.transpileModule(source, {
  compilerOptions: { module: ts.ModuleKind.CommonJS, target: ts.ScriptTarget.ES2022 },
}).outputText;

for (const [id, expected, reason] of [
  ['length', 'partial', 'output_truncated'],
  ['stream_interrupted', 'partial', 'provider_interrupted'],
  ['stop', 'completed', null],
  ['budget', 'failed', null],
]) {
  const exports = {};
  const raw = readFileSync(resolve(frames, id + '.sse'), 'utf8');
  const statuses = [];
  const metadata = [];
  let requests = 0;
  vm.runInNewContext(code, {
    exports, TextDecoder, Map, Set, DOMException, URLSearchParams, setTimeout, clearTimeout,
    fetch: async () => {
      requests += 1;
      assert.equal(requests, 1);
      return new Response(raw, { headers: { 'content-type': 'text/event-stream' } });
    },
  });
  const client = exports.createAgentClient({runs: '/fixture/runs', service: 'fixture', headers: () => ({})});
  let failure;
  try {
    await client.runAgentStream('Fixture', [], {
      csrfToken: '', onStatus: (status) => statuses.push(status),
      onMetadata: (meta) => metadata.push(meta),
    }, () => {});
  } catch (error) {
    failure = error;
  }
  assert.equal(statuses.at(-1), expected);
  if (reason) assert.ok(metadata.at(-1).partial_reasons[reason]);
  if (expected === 'failed') assert.ok(failure);
  else assert.equal(failure, undefined);
  console.log(`${id}: FE=${expected}, requests=${requests}`);
}
