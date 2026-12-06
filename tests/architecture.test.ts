import { describe, expect, it } from 'vitest';
import { readFileSync } from 'node:fs';
import { ArchitectureSchema, validateArchitecture } from '../schemas/index.js';

function fixture() {
  return ArchitectureSchema.parse(JSON.parse(readFileSync(new URL('../public/data/research/R-001-HDAI/architecture/manifest.json', import.meta.url), 'utf8')));
}

describe('Architecture data integrity', () => {
  it('accepts the tracked snapshots with the proposed target separately classified', () => {
    expect(validateArchitecture(fixture())).toEqual([]);
  });

  it('rejects duplicate IDs and relationships to inactive components', () => {
    const data = fixture();
    data.components.push(data.components[0]);
    data.relationships[0].target = 'missing';
    expect(validateArchitecture(data)).toContain('Duplicate component ID');
    expect(validateArchitecture(data)).toContainEqual(expect.stringMatching(/^Unknown or inactive relationship/));
  });

  it('rejects verified evidence without a public artifact and a missing snapshot', () => {
    const data = fixture();
    data.evidence[0].status = 'verified';
    data.changes[0].before = 'missing';
    expect(validateArchitecture(data)).toContainEqual(expect.stringMatching(/^Verified evidence has no artifact/));
    expect(validateArchitecture(data)).toContainEqual(expect.stringMatching(/^Unknown change snapshot/));
  });
});
