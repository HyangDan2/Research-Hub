import { describe, expect, it } from 'vitest';
import { missionTasks, parseMissionSnapshot, type MissionTask } from '../src/workspaces/mission/snapshot';

const item: MissionTask = {
  id: 'work-1', project: 'Example', title: '저장 결과 점검', state: 'owner',
  status: '실기 대기', assignee: 'PO', summary: '확인 전', next: '파일 열기',
  updatedAt: '2026-01-03T12:00:00+09:00', links: [{ label: '증거', url: 'https://example.com/result' }],
};
const envelope = (tasks: unknown[]) => JSON.stringify({ schemaVersion: 1, reviewedAt: item.updatedAt, tasks });
describe('Mission Control snapshot', () => {
  it('keeps unfinished work out of the archive and searches Korean task text', () => {
    const data = parseMissionSnapshot(envelope([item, { ...item, id: 'work-2', state: 'archived' }]));
    expect(missionTasks(data, 'owner', '저장').map((t) => t.id)).toEqual(['work-1']);
    expect(missionTasks(data, 'archived', '').map((t) => t.id)).toEqual(['work-2']);
    expect(missionTasks(data, 'delegated', '')).toEqual([]);
  });
  it('sorts by actual timestamp across timezone offsets', () => {
    const data = parseMissionSnapshot(envelope([item, { ...item, id: 'work-2', updatedAt: '2026-01-03T04:00:00Z' }]));
    expect(missionTasks(data, 'owner', '').map((t) => t.id)).toEqual(['work-2', 'work-1']);
  });
  it.each(['javascript:alert(1)', 'https://user:pass@example.com/', 'file:///tmp/test', 'http://example.com/'])('rejects unsafe URLs: %s', (url) => {
    expect(() => parseMissionSnapshot(envelope([{ ...item, links: [{ label: '증거', url }] }]))).toThrow();
  });
  it('rejects duplicate IDs, unsupported statuses and invalid JSON', () => {
    for (const bad of [envelope([item, item]), envelope([{ ...item, state: 'unknown' }]), '{oops']) {
      expect(() => parseMissionSnapshot(bad)).toThrow();
    }
  });
});
