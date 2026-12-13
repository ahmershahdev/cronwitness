import assert from 'node:assert/strict';
import test from 'node:test';
import { cronJobWitnessRows, runMeasurements, trendData, witnessRows } from '../src/model.ts';

test('takes the latest verdict and sorts the witnessed jobs by namespace', () => {
  const rows = witnessRows([
    {
      metadata: { uid: 'b', name: 'export-check', namespace: 'operations' },
      spec: { cronJobName: 'daily-export' },
      status: { runs: [{ verdict: 'Confirmed' }, { verdict: 'Contradicted' }] },
    },
    {
      metadata: { uid: 'a', name: 'backup-check', namespace: 'backups' },
      spec: { cronJobName: 'backup' },
      status: { runs: [{}] },
    },
  ]);
  assert.deepEqual(
    rows.map((row) => [row.uid, row.cronJob, row.verdict]),
    [
      ['a', 'backup', 'Pending'],
      ['b', 'daily-export', 'Contradicted'],
    ]
  );
});

test('trend points preserve missing output and include measured duration', () => {
  const run = {
    finishedAt: '2026-12-13T04:01:00Z',
    startedAt: '2026-12-13T04:00:00Z',
    checks: [{ name: 'rows', measurements: { rowCount: 16, exists: true } }],
  };
  assert.deepEqual(
    [...runMeasurements(run)],
    [
      ['rows.rowCount', 16],
      ['durationSeconds', 60],
    ]
  );
  assert.deepEqual(trendData([run, { ...run, checks: [] }], 'rows.rowCount'), [
    { finishedAt: run.finishedAt, value: 16 },
    { finishedAt: run.finishedAt, value: null },
  ]);
});

test('supports a Witness without a recorded Job', () => {
  const [row] = witnessRows([
    {
      metadata: { uid: 'new', name: 'new', namespace: 'default' },
      spec: { cronJobName: 'export' },
    },
  ]);
  assert.equal(row.verdict, 'No runs');
});

test('the CronJob panel matches both name and namespace', () => {
  const fixture = [
    {
      metadata: { uid: 'selected', name: 'export-check', namespace: 'production' },
      spec: { cronJobName: 'export' },
    },
    {
      metadata: { uid: 'other-job', name: 'backup-check', namespace: 'production' },
      spec: { cronJobName: 'backup' },
    },
    {
      metadata: { uid: 'other-namespace', name: 'export-check', namespace: 'staging' },
      spec: { cronJobName: 'export' },
    },
  ];
  assert.deepEqual(
    cronJobWitnessRows(fixture, 'production', 'export').map((row) => row.uid),
    ['selected']
  );
});
