import assert from 'node:assert/strict';
import test from 'node:test';
import { witnessRows } from '../src/model.ts';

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
  assert.deepEqual(rows.map(row => [row.uid, row.cronJob, row.verdict]), [
    ['a', 'backup', 'Pending'],
    ['b', 'daily-export', 'Contradicted'],
  ]);
});

test('supports a Witness without a recorded Job', () => {
  const [row] = witnessRows([
    { metadata: { uid: 'new', name: 'new', namespace: 'default' }, spec: { cronJobName: 'export' } },
  ]);
  assert.equal(row.verdict, 'No runs');
});
