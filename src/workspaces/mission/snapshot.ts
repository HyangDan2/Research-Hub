import { z } from 'zod';

export const states = {
  owner: '내가 할 일',
  delegated: '맡겨둔 일',
  archived: '완료 아카이브',
} as const;

const short = z.string().trim().min(1).max(200);
const prose = z.string().trim().min(1).max(1000);
const date = z.string().datetime({ offset: true });
const link = z.object({
  label: short,
  url: z.string().url().max(2048).refine((value) => {
    const url = new URL(value);
    return url.protocol === 'https:' && !url.username && !url.password;
  }),
}).strict();
const task = z.object({
  id: short, project: short, title: short, state: z.enum(['owner', 'delegated', 'archived']),
  status: short, assignee: short, summary: prose, next: prose, updatedAt: date,
  links: z.array(link).min(1).max(5),
}).strict();
const snapshot = z.object({
  schemaVersion: z.literal(1), reviewedAt: date, tasks: z.array(task).max(300),
}).strict().refine(({ tasks }) => new Set(tasks.map(({ id }) => id)).size === tasks.length);

export type MissionSnapshot = z.infer<typeof snapshot>;
export type MissionTask = z.infer<typeof task>;
export type MissionState = MissionTask['state'];

export function parseMissionSnapshot(text: string): MissionSnapshot {
  return snapshot.parse(JSON.parse(text));
}

export function missionTasks(data: MissionSnapshot | undefined, state: MissionState, query: string) {
  const needle = query.trim().toLocaleLowerCase('ko');
  return (data?.tasks ?? []).filter((t) => t.state === state && (!needle ||
    [t.project, t.title, t.status, t.assignee, t.summary, t.next].join(' ').toLocaleLowerCase('ko').includes(needle)))
    .sort((a, b) => Date.parse(b.updatedAt) - Date.parse(a.updatedAt) || a.id.localeCompare(b.id));
}
