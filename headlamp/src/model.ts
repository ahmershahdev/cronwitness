import type { KubeObjectInterface } from '@kinvolk/headlamp-plugin/lib/k8s/cluster';

export type Verdict = 'Confirmed' | 'Doubtful' | 'Contradicted' | 'Unverified';

export interface WitnessRun {
  jobUid: string;
  jobName: string;
  startedAt: string | null;
  finishedAt: string;
  kubernetesOutcome: 'Complete' | 'Failed';
  verdict?: Verdict;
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
      verdict: run ? (run.verdict ?? 'Pending') : 'No runs',
    };
  });
  return rows.sort(
    (left, right) =>
      left.namespace.localeCompare(right.namespace) ||
      left.cronJob.localeCompare(right.cronJob) ||
      left.name.localeCompare(right.name)
  );
}
