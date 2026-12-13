import { SectionBox } from '@kinvolk/headlamp-plugin/lib/CommonComponents';
import {
  Alert,
  Button,
  LinearProgress,
  MenuItem,
  Stack,
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableRow,
  TextField,
  Typography,
  useTheme,
} from '@mui/material';
import React, { useState } from 'react';
import { useParams } from 'react-router-dom';
import { Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import { runMeasurements, trendData } from './model';
import type { WitnessRun } from './model';
import { Witness } from './witness';

function finishedLabel(value: string) {
  return new Date(value).toLocaleString(undefined, { dateStyle: 'medium', timeStyle: 'short' });
}

function OutputTrend({ runs }: { runs: WitnessRun[] }) {
  const theme = useTheme();
  const [metric, setMetric] = useState('');
  const options = [...new Set(runs.flatMap((run) => [...runMeasurements(run).keys()]))];
  if (!options.length) return null;
  const selected = options.includes(metric) ? metric : options[0];

  return (
    <SectionBox title="Output trend">
      <TextField
        select
        size="small"
        label="Measurement"
        value={selected}
        onChange={(event) => setMetric(event.target.value)}
      >
        {options.map((name) => (
          <MenuItem key={name} value={name}>
            {name}
          </MenuItem>
        ))}
      </TextField>
      <ResponsiveContainer width="100%" height={220}>
        <LineChart data={trendData(runs, selected)}>
          <XAxis dataKey="finishedAt" tickFormatter={finishedLabel} />
          <YAxis />
          <Tooltip labelFormatter={finishedLabel} />
          <Line
            type="linear"
            dataKey="value"
            name={selected}
            stroke={theme.palette.primary.main}
            strokeWidth={2}
          />
        </LineChart>
      </ResponsiveContainer>
    </SectionBox>
  );
}

function CheckDetails({ run }: { run: WitnessRun }) {
  return (
    <SectionBox title={`Check details for ${run.jobName}`}>
      {run.verificationNote && <Typography>{run.verificationNote}</Typography>}
      {!run.verificationNote && !run.checks?.length && (
        <Typography>Check results are pending.</Typography>
      )}
      <Stack spacing={2}>
        {run.checks?.map((check) => (
          <div key={check.name}>
            <Typography component="h3" variant="subtitle1">
              {check.name} · {check.verdict}
            </Typography>
            <Typography>{check.reason}</Typography>
            <dl>
              {Object.entries(check.measurements).map(([name, value]) => (
                <React.Fragment key={name}>
                  <dt>{name}</dt>
                  <dd>{String(value)}</dd>
                </React.Fragment>
              ))}
            </dl>
          </div>
        ))}
        {run.anomalies?.map((item) => (
          <Alert severity="warning" key={item.metric}>
            {item.metric} was {item.observed}, expected {item.expectedMin} to {item.expectedMax}.
          </Alert>
        ))}
      </Stack>
    </SectionBox>
  );
}

export function RunHistory({ runs }: { runs: WitnessRun[] }) {
  const [selectedUid, setSelectedUid] = useState('');
  const selected = runs.find((run) => run.jobUid === selectedUid) ?? runs.at(-1);
  if (!selected) return <Typography>No recorded runs.</Typography>;

  return (
    <>
      <OutputTrend runs={runs} />
      <SectionBox title="Run history">
        <Table size="small" aria-label="Run history">
          <TableHead>
            <TableRow>
              <TableCell>Job</TableCell>
              <TableCell>Finished</TableCell>
              <TableCell>Kubernetes result</TableCell>
              <TableCell>Output verdict</TableCell>
            </TableRow>
          </TableHead>
          <TableBody>
            {[...runs].reverse().map((run) => (
              <TableRow key={run.jobUid} selected={selected.jobUid === run.jobUid}>
                <TableCell>
                  <Button
                    aria-pressed={selected.jobUid === run.jobUid}
                    onClick={() => setSelectedUid(run.jobUid)}
                  >
                    {run.jobName}
                  </Button>
                </TableCell>
                <TableCell>{finishedLabel(run.finishedAt)}</TableCell>
                <TableCell>{run.kubernetesOutcome}</TableCell>
                <TableCell>{run.verdict ?? 'Pending'}</TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      </SectionBox>
      <CheckDetails run={selected} />
    </>
  );
}

export function WitnessDetails() {
  const { namespace, name } = useParams<{ namespace: string; name: string }>();
  const [witness, error] = Witness.useGet(name, namespace);
  if (error) return <Alert severity="error">Could not load this Witness.</Alert>;
  if (!witness) return <LinearProgress aria-label="Loading Witness" />;
  const resource = witness.jsonData;
  return (
    <SectionBox title={resource.spec.cronJobName}>
      <Typography>
        Witness {namespace}/{name}
      </Typography>
      <RunHistory runs={resource.status?.runs ?? []} />
    </SectionBox>
  );
}
