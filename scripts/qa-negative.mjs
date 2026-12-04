/**
 * Negative data-contract suite (QA-14 / QA-17 evidence).
 *
 * Copies the published dataset, breaks one rule per case, and runs the real
 * validator (`scripts/validate-data.mjs`) against the copy. A case passes only
 * when the validator exits non-zero *and* names the rule that should catch it —
 * proving the guard exists instead of trusting a green run.
 *
 *   node scripts/qa-negative.mjs        # standalone table
 */
import { execFile } from 'node:child_process';
import { cp, mkdtemp, readFile, rm, writeFile } from 'node:fs/promises';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { promisify } from 'node:util';

const execFileAsync = promisify(execFile);
const here = path.dirname(fileURLToPath(import.meta.url));
const PROJECT = path.resolve(here, '..');

const BENCHMARK = 'data/research/R-001-HDAI/benchmarks/benchmark.json';
const EVIDENCE = 'data/research/R-001-HDAI/evidence/evidence.json';
const RESEARCH = 'data/research/R-001-HDAI/research.json';

const CASES = [
  {
    id: 'fabricated-metric',
    description: 'A 0–100 score appears while the benchmark is still pending',
    file: BENCHMARK,
    expect: /score-without-run|pending-with-data/,
    mutate: (document) => {
      document.metrics.retrieval = 87.5;
    },
  },
  {
    id: 'dangling-run-reference',
    description: 'Evidence links a benchmark run that does not exist',
    file: EVIDENCE,
    expect: /missing-benchmark-run/,
    mutate: (document) => {
      document.experiments[0].benchmarkRunId = 'RUN-999';
      document.experiments[0].status = 'completed';
    },
  },
  {
    id: 'verified-without-sanitizing',
    description: 'Evidence claims verification without a sanitized artifact',
    file: EVIDENCE,
    expect: /verified-unsanitized|verified-without-review/,
    mutate: (document) => {
      document.artifacts.push({
        id: 'ART-999',
        experimentId: 'E-001',
        label: 'synthetic artifact',
        path: 'evidence/ART-999.json',
        sha256: '0000000000000000000000000000000000000000000000000000000000000000',
        verification: 'verified',
        sanitized: false,
        reviewedAt: null,
        reviewNote: null,
      });
    },
  },
  {
    id: 'forbidden-aggregate-score',
    description: 'An Overall Intelligence Score is added to the dataset',
    file: BENCHMARK,
    expect: /forbidden-aggregate-score|schema/,
    mutate: (document) => {
      document.overallScore = 88;
    },
  },
  {
    id: 'broken-schema',
    description: 'A required research field is removed',
    file: RESEARCH,
    expect: /question/,
    mutate: (document) => {
      delete document.question;
    },
  },
];

async function runValidator(publicDir) {
  try {
    const { stdout, stderr } = await execFileAsync(process.execPath, ['scripts/validate-data.mjs', `--public=${publicDir}`], {
      cwd: PROJECT,
      maxBuffer: 8 * 1024 * 1024,
    });
    return { code: 0, output: `${stdout}\n${stderr}` };
  } catch (error) {
    return { code: error.code ?? 1, output: `${error.stdout ?? ''}\n${error.stderr ?? ''}` };
  }
}

/**
 * @returns {Promise<Array<{case: string, detected: boolean, expected: string, exitCode: number, evidence: string}>>}
 */
export async function runNegativeSuite({ keep = false } = {}) {
  const root = await mkdtemp(path.join(os.tmpdir(), 'rh-negative-'));
  const results = [];
  try {
    const control = path.join(root, 'control', 'public');
    await cp(path.join(PROJECT, 'public'), control, { recursive: true });
    const baselineRun = await runValidator(control);
    results.push({
      case: 'published-dataset (control)',
      expected: 'accepted (exit 0)',
      detected: baselineRun.code === 0,
      exitCode: baselineRun.code,
      evidence: baselineRun.output.trim().split('\n').slice(-1)[0] ?? '',
    });

    for (const testCase of CASES) {
      const publicDir = path.join(root, testCase.id, 'public');
      await cp(path.join(PROJECT, 'public'), publicDir, { recursive: true });
      const file = path.join(publicDir, testCase.file);
      const document = JSON.parse(await readFile(file, 'utf8'));
      testCase.mutate(document);
      await writeFile(file, `${JSON.stringify(document, null, 2)}\n`, 'utf8');

      const run = await runValidator(publicDir);
      const matched = testCase.expect.test(run.output);
      const evidenceLine =
        run.output
          .split('\n')
          .map((line) => line.trim())
          .filter((line) => line.startsWith('✕'))
          .slice(0, 2)
          .join(' | ') || run.output.trim().split('\n').slice(-1)[0];
      results.push({
        case: testCase.id,
        description: testCase.description,
        expected: String(testCase.expect),
        detected: run.code !== 0 && matched,
        exitCode: run.code,
        evidence: evidenceLine.slice(0, 300),
      });
    }
  } finally {
    if (!keep) await rm(root, { recursive: true, force: true });
  }
  return results;
}

if (import.meta.url === `file://${process.argv[1]}`) {
  const suite = await runNegativeSuite();
  console.log('HD2Lab Research Hub — negative data-contract suite');
  for (const item of suite) {
    console.log(`  ${item.detected ? '✓' : '✕'} ${item.case} (exit ${item.exitCode}) — ${item.evidence}`);
  }
  const failed = suite.filter((item) => !item.detected);
  console.log(failed.length === 0 ? `\nPASS — ${suite.length} cases behave as required` : `\nFAIL — ${failed.length} case(s)`);
  process.exitCode = failed.length === 0 ? 0 : 1;
}
