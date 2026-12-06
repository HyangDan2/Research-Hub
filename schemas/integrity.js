/**
 * Cross-document research integrity rules (BENCH-03 / WS-05 / ARCH-03).
 *
 * Schema validation proves each file has the right shape. These rules prove the
 * files agree with each other and that no score can appear without a
 * measurement, a normalisation formula and a traceable evidence chain.
 *
 * Shared by `scripts/validate-data.mjs`, `tests/integrity.test.ts` and the app's
 * dataset loader, so a bad dataset fails identically everywhere.
 */

const REQUIRED_GROUPS = ['pure-llm', 'basic-agent', 'agcore-full'];
const FORBIDDEN_RESULT_KEYS = [/^(overall|total|composite)[-_ ]?score$/i, /^intelligence[-_ ]?(gain|score)$/i];

/** @typedef {'error' | 'warning'} IssueLevel */
/** @typedef {{ level: IssueLevel, code: string, path: string, message: string }} IntegrityIssue */

function issue(level, code, path, message) {
  return { level, code, path, message };
}

function duplicates(ids) {
  const seen = new Set();
  const dup = new Set();
  for (const id of ids) {
    if (seen.has(id)) dup.add(id);
    seen.add(id);
  }
  return [...dup];
}

function walkKeys(node, visit, path = '$') {
  if (Array.isArray(node)) {
    node.forEach((item, index) => walkKeys(item, visit, `${path}[${index}]`));
    return;
  }
  if (node && typeof node === 'object') {
    for (const [key, value] of Object.entries(node)) {
      visit(key, `${path}.${key}`);
      walkKeys(value, visit, `${path}.${key}`);
    }
  }
}

/**
 * @param {{
 *   manifest: any,
 *   research: any,
 *   benchmark: any,
 *   publications: any,
 *   evidence: any,
 * }} dataset
 * @returns {{ ok: boolean, issues: IntegrityIssue[] }}
 */
export function validateDataset(dataset) {
  /** @type {IntegrityIssue[]} */
  const issues = [];
  const { manifest, research, benchmark, publications, evidence } = dataset;

  const researchId = research.id;
  const files = [
    ['benchmark', benchmark.researchId, 'benchmark.researchId'],
    ['publications', publications.researchId, 'publications.researchId'],
    ['evidence', evidence.researchId, 'evidence.researchId'],
  ];
  for (const [name, value, path] of files) {
    if (value !== researchId) {
      issues.push(
        issue('error', 'research-id-mismatch', path, `${name} belongs to "${value}" but research.id is "${researchId}"`)
      );
    }
  }
  if (manifest.researches.every((entry) => entry.id !== researchId)) {
    issues.push(issue('error', 'research-not-in-manifest', 'manifest.researches', `"${researchId}" is missing from the manifest`));
  }

  /* ---- ids ---------------------------------------------------------------- */
  for (const [path, ids] of [
    ['manifest.researches', manifest.researches.map((entry) => entry.id)],
    ['manifest.planned', manifest.planned.map((entry) => entry.id)],
    ['benchmark.runs', benchmark.runs.map((run) => run.id)],
    ['benchmark.groups', benchmark.groups.map((group) => group.id)],
    ['publications.publications', publications.publications.map((item) => item.id)],
    ['evidence.experiments', evidence.experiments.map((item) => item.id)],
    ['evidence.artifacts', evidence.artifacts.map((item) => item.id)],
  ]) {
    for (const id of duplicates(ids)) {
      issues.push(issue('error', 'duplicate-id', path, `duplicate id "${id}"`));
    }
  }

  /* ---- experimental groups ------------------------------------------------ */
  const groupIds = new Set(benchmark.groups.map((group) => group.id));
  for (const required of REQUIRED_GROUPS) {
    if (!groupIds.has(required)) {
      issues.push(issue('error', 'missing-experimental-group', 'benchmark.groups', `required group "${required}" is missing`));
    }
  }

  /* ---- metric definitions ------------------------------------------------- */
  const metricById = new Map(research.metrics.map((metric) => [metric.id, metric]));
  for (const key of Object.keys(benchmark.metrics)) {
    if (!metricById.has(key)) {
      issues.push(issue('error', 'unknown-metric', 'benchmark.metrics', `metric "${key}" is not defined in the research metadata`));
    }
  }
  benchmark.runs.forEach((run, index) => {
    for (const key of Object.keys(run.metrics)) {
      if (!metricById.has(key)) {
        issues.push(
          issue('error', 'unknown-metric', `benchmark.runs[${index}].metrics`, `run "${run.id}" reports undefined metric "${key}"`)
        );
      }
    }
  });

  /* ---- a score needs a measurement, a run and a normalisation ------------- */
  for (const [metricId, value] of Object.entries(benchmark.metrics)) {
    if (value === null) continue;
    const definition = metricById.get(metricId);
    if (!definition) continue;
    if (!definition.normalization) {
      issues.push(
        issue(
          'error',
          'score-without-normalization',
          `benchmark.metrics.${metricId}`,
          `metric "${metricId}" has a value but no normalisation formula is defined`
        )
      );
    }
    const measured = benchmark.runs.filter((run) => run.status === 'completed' && run.metrics[metricId] !== undefined);
    if (measured.length === 0) {
      issues.push(
        issue(
          'error',
          'score-without-run',
          `benchmark.metrics.${metricId}`,
          `metric "${metricId}" has a value but no completed run measures it`
        )
      );
    }
  }

  /* ---- benchmark state must match its content ------------------------------ */
  const anyMeasured = Object.values(benchmark.metrics).some((value) => value !== null);
  if (benchmark.status === 'pending' && (anyMeasured || benchmark.runs.length > 0)) {
    issues.push(
      issue('error', 'pending-with-data', 'benchmark.status', 'status "pending" cannot carry metric values or runs')
    );
  }
  if (benchmark.status === 'complete' && benchmark.runs.some((run) => run.status !== 'completed')) {
    issues.push(
      issue('error', 'complete-with-unfinished-runs', 'benchmark.runs', 'status "complete" requires every run to be completed')
    );
  }

  /* ---- runs, evidence and verification ------------------------------------ */
  const experimentById = new Map(evidence.experiments.map((item) => [item.id, item]));
  const artifactById = new Map(evidence.artifacts.map((item) => [item.id, item]));
  const runIds = new Set(benchmark.runs.map((run) => run.id));

  benchmark.runs.forEach((run, index) => {
    const path = `benchmark.runs[${index}]`;
    if (run.status === 'completed' && run.evidenceIds.length === 0) {
      issues.push(
        issue('error', 'completed-run-without-evidence', path, `completed run "${run.id}" has no evidence artifact`)
      );
    }
    if (run.status === 'completed' && Object.keys(run.metrics).length === 0) {
      issues.push(issue('error', 'completed-run-without-metrics', path, `completed run "${run.id}" reports no metrics`));
    }
    run.evidenceIds.forEach((evidenceId, evidenceIndex) => {
      if (!artifactById.has(evidenceId)) {
        issues.push(
          issue('error', 'missing-evidence', `${path}.evidenceIds[${evidenceIndex}]`, `unknown evidence artifact "${evidenceId}"`)
        );
      }
    });
    if (run.status === 'completed' && run.condition.trials === null) {
      issues.push(issue('warning', 'trials-unrecorded', `${path}.condition.trials`, `completed run "${run.id}" does not record its trial count`));
    }
  });

  evidence.artifacts.forEach((artifact, index) => {
    const path = `evidence.artifacts[${index}]`;
    if (!experimentById.has(artifact.experimentId)) {
      issues.push(issue('error', 'orphan-artifact', path, `artifact "${artifact.id}" links to unknown experiment "${artifact.experimentId}"`));
    }
    if (artifact.verification === 'verified' && artifact.sanitized !== true) {
      issues.push(issue('error', 'verified-unsanitized', path, `artifact "${artifact.id}" is verified but not sanitized`));
    }
    if (artifact.verification === 'verified' && artifact.reviewedAt === null) {
      issues.push(issue('error', 'verified-without-review', path, `artifact "${artifact.id}" is verified without a review timestamp`));
    }
  });

  evidence.experiments.forEach((experiment, index) => {
    const path = `evidence.experiments[${index}]`;
    if (experiment.benchmarkRunId !== null && !runIds.has(experiment.benchmarkRunId)) {
      issues.push(issue('error', 'missing-benchmark-run', path, `experiment "${experiment.id}" links to unknown run "${experiment.benchmarkRunId}"`));
    }
    if (experiment.result && experiment.result.status === 'measured') {
      const verified = evidence.artifacts.some(
        (artifact) => artifact.experimentId === experiment.id && artifact.verification === 'verified'
      );
      if (!verified) {
        issues.push(
          issue('error', 'measured-without-verified-evidence', path, `experiment "${experiment.id}" publishes measurements without a verified artifact`)
        );
      }
    }
  });

  /* ---- publications ------------------------------------------------------- */
  publications.publications.forEach((publication, index) => {
    const path = `publications.publications[${index}]`;
    if (publication.researchId !== researchId) {
      issues.push(issue('error', 'publication-research-mismatch', path, `publication "${publication.id}" belongs to "${publication.researchId}"`));
    }
    const publishesResults = publication.type === 'technical-report' || publication.type === 'dataset';
    if (publishesResults && publication.status === 'published' && publication.evidenceIds.length === 0 && publication.benchmarkRunIds.length === 0) {
      issues.push(
        issue('warning', 'published-without-links', path, `publication "${publication.id}" is published but links no run or evidence`)
      );
    }
    publication.benchmarkRunIds.forEach((runId, runIndex) => {
      if (!runIds.has(runId)) {
        issues.push(issue('error', 'missing-benchmark-run', `${path}.benchmarkRunIds[${runIndex}]`, `unknown run "${runId}"`));
      }
    });
    publication.evidenceIds.forEach((evidenceId, evidenceIndex) => {
      if (!artifactById.has(evidenceId)) {
        issues.push(issue('error', 'missing-evidence', `${path}.evidenceIds[${evidenceIndex}]`, `unknown evidence "${evidenceId}"`));
      }
    });
  });

  /* ---- no aggregate intelligence score anywhere ---------------------------- */
  for (const [name, document] of Object.entries({ research, benchmark, publications, evidence })) {
    walkKeys(document, (key, path) => {
      if (FORBIDDEN_RESULT_KEYS.some((pattern) => pattern.test(key))) {
        issues.push(
          issue('error', 'forbidden-aggregate-score', `${name}${path.slice(1)}`, `aggregate score field "${key}" is not allowed (BENCH-03)`)
        );
      }
    });
  }

  return { ok: issues.every((entry) => entry.level !== 'error'), issues };
}

/** @param {import('./architecture.js').Architecture} data */
export function validateArchitecture(data) {
  /** @type {string[]} */
  const issues = [];
  /** @param {string} kind @param {Array<{id: string}>} entries */
  const unique = (kind, entries) => {
    const ids = new Set(entries.map(({ id }) => id));
    if (ids.size !== entries.length) issues.push(`Duplicate ${kind} ID`);
    return ids;
  };
  const components = unique('component', data.components);
  unique('diagram', data.diagrams);
  unique('metric', data.metrics);
  unique('change revision', data.changes.map((item) => ({ id: `${item.id}/${item.revision}` })));
  const evidence = unique('evidence', data.evidence);
  const snapshots = unique('snapshot', data.snapshots);
  const current = data.snapshots.find((item) => item.id === 'current');
  if (!current || current.environment === 'proposed') issues.push('Current snapshot must be observed');
  for (const item of data.snapshots) {
    if (item.active.some((id) => !components.has(id)) || item.owners.some((id) => !item.active.includes(id))) {
      issues.push(`Invalid snapshot component: ${item.id}`);
    }
    if (new Set(item.owners).size !== item.owners.length) issues.push(`Duplicate owner: ${item.id}`);
  }
  for (const component of data.components) {
    if (component.repository && !data.repositories[component.repository]) issues.push(`Unknown repository: ${component.id}`);
    if (!evidence.has(component.evidence)) issues.push(`Missing component evidence: ${component.id}`);
  }
  for (const edge of data.relationships) {
    if (!current?.active.includes(edge.source) || !current.active.includes(edge.target)) {
      issues.push(`Unknown or inactive relationship: ${edge.source} → ${edge.target}`);
    }
  }
  for (const change of data.changes) {
    if (![change.before, change.after, change.target].every((id) => snapshots.has(id))) issues.push(`Unknown change snapshot: ${change.id}`);
    if (data.snapshots.find((item) => item.id === change.target)?.environment !== 'proposed') issues.push(`Invalid target snapshot: ${change.id}`);
    for (const impact of change.impacts) {
      if (!components.has(impact.component)) issues.push(`Unknown change component: ${impact.component}`);
      const after = data.snapshots.find(({ id }) => id === change.after);
      if (impact.type === 'REMOVED' && after?.active.includes(impact.component)) issues.push(`Removed component still active: ${impact.component}`);
    }
  }
  for (const diagram of data.diagrams) {
    const snapshot = data.snapshots.find(({ id }) => id === diagram.snapshot);
    if (!snapshot || (diagram.mode === 'target') !== (snapshot.environment === 'proposed')) issues.push(`Invalid diagram snapshot: ${diagram.id}`);
  }
  for (const metric of data.metrics) {
    if (!evidence.has(metric.evidence)) issues.push(`Missing metric evidence: ${metric.id}`);
    if (metric.denominator !== null && metric.value !== null && metric.group !== 'structure' && metric.value > metric.denominator) {
      issues.push(`Metric exceeds denominator: ${metric.id}`);
    }
  }
  for (const item of data.evidence) {
    if (item.status === 'verified' && !item.url) issues.push(`Verified evidence has no artifact: ${item.id}`);
  }
  return issues;
}
