import type { KubeObjectInterface } from '@kinvolk/headlamp-plugin/lib/k8s/cluster';

export type Verdict = 'Confirmed' | 'Doubtful' | 'Contradicted' | 'Unverified';

export interface WitnessRun {
  jobUid: string;
  jobName: string;
  startedAt: string | null;
  finishedAt: string;
  kubernetesOutcome: 'Complete' | 'Failed';
  verdict?: Verdict;
  verificationNote?: string;
  checks?: Array<{
    name: string;
    verdict: Verdict;
    reason: string;
    measurements: Record<string, string | number | boolean>;
  }>;
  anomalies?: Array<{
    metric: string;
    observed: number;
    expectedMin: number;
    expectedMax: number;
  }>;
}

export interface WitnessData extends KubeObjectInterface {
  metadata: KubeObjectInterface['metadata'] & { uid: string; namespace: string };
  spec: { cronJobName: string };
  status?: { runs?: WitnessRun[] };
}

export interface WitnessRow {
  uid: string;
  name: string;
  namespace: string;
  cronJob: string;
  verdict: Verdict | 'Pending' | 'No runs';
}

export function witnessRows(witnesses: WitnessData[]): WitnessRow[] {
  const rows = witnesses.map(({ metadata, spec, status }): WitnessRow => {
    const run = status?.runs?.at(-1);
    return {
      uid: metadata.uid,
      name: metadata.name,
      namespace: metadata.namespace,
      cronJob: spec.cronJobName,
      verdict: run ? run.verdict ?? 'Pending' : 'No runs',
    };
  });
  return rows.sort(
    (left, right) =>
      left.namespace.localeCompare(right.namespace) ||
      left.cronJob.localeCompare(right.cronJob) ||
      left.name.localeCompare(right.name)
  );
}

export function filterWitnessRows(rows: WitnessRow[], query: string, verdict: string) {
  const search = query.trim().toLowerCase();
  return rows.filter((row) =>
    (!verdict || row.verdict === verdict) &&
    [row.cronJob, row.namespace, row.name].some((value) => value.toLowerCase().includes(search))
  );
}

export function cronJobWitnessRows(witnesses: WitnessData[], namespace: string, cronJob: string) {
  return witnessRows(
    witnesses.filter(
      (witness) => witness.metadata.namespace === namespace && witness.spec.cronJobName === cronJob
    )
  );
}

export function runMeasurements(run: WitnessRun): Map<string, number> {
  const result = new Map<string, number>();
  for (const check of run.checks ?? []) {
    for (const [name, value] of Object.entries(check.measurements)) {
      if (typeof value === 'number' && Number.isFinite(value)) {
        result.set(`${check.name}.${name}`, value);
      }
    }
  }
  if (run.startedAt) {
    const seconds = (Date.parse(run.finishedAt) - Date.parse(run.startedAt)) / 1000;
    if (Number.isFinite(seconds) && seconds >= 0) result.set('durationSeconds', seconds);
  }
  return result;
}

export function trendData(runs: WitnessRun[], metric: string) {
  return runs.map((run) => ({
    finishedAt: run.finishedAt,
    value: runMeasurements(run).get(metric) ?? null,
  }));
}
