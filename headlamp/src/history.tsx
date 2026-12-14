import { SectionBox } from '@kinvolk/headlamp-plugin/lib/CommonComponents';
import {
  Alert,
  Box,
  Breadcrumbs,
  Button,
  Divider,
  LinearProgress,
  MenuItem,
  Paper,
  Stack,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  TextField,
  Typography,
  useTheme,
} from '@mui/material';
import React, { useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import { runMeasurements, trendData } from './model';
import type { WitnessRun } from './model';
import { SummaryCard, surface, VerdictBadge } from './presentation';
import { witnessListUrl } from './routes';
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
  const firstDay = new Date(runs[0].finishedAt).toDateString();
  const spansDays = runs.some((run) => new Date(run.finishedAt).toDateString() !== firstDay);
  const tickFormat = new Intl.DateTimeFormat(undefined, spansDays
    ? { month: 'short', day: 'numeric', hour: 'numeric', minute: '2-digit' }
    : { timeStyle: 'medium' });

  return (
    <Paper component="section" aria-label="Output trend" variant="outlined" sx={{ ...surface, p: 2.5 }}>
      <Stack direction={{ xs: 'column', sm: 'row' }} spacing={1.5} justifyContent="space-between"
        alignItems={{ sm: 'center' }} sx={{ mb: 2 }}>
        <Typography component="h3" variant="h6">Output trend</Typography>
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
      </Stack>
      <ResponsiveContainer width="100%" height={230}>
        <LineChart data={trendData(runs, selected)}>
          <CartesianGrid vertical={false} stroke={theme.palette.divider} strokeDasharray="4 4" />
          <XAxis dataKey="finishedAt" minTickGap={28} tickLine={false} axisLine={false}
            tick={{ fill: theme.palette.text.secondary, fontSize: 11 }}
            tickFormatter={(value) => tickFormat.format(new Date(value))} />
          <YAxis tickLine={false} axisLine={false} width={48}
            tick={{ fill: theme.palette.text.secondary, fontSize: 11 }} />
          <Tooltip labelFormatter={finishedLabel}
            contentStyle={{ background: theme.palette.background.paper, borderColor: theme.palette.divider,
              borderRadius: 8, color: theme.palette.text.primary }}
            itemStyle={{ color: theme.palette.text.primary }} />
          <Line
            type="linear"
            dataKey="value"
            name={selected}
            stroke={theme.palette.primary.main}
            strokeWidth={2}
            isAnimationActive={false}
          />
        </LineChart>
      </ResponsiveContainer>
    </Paper>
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
          <Paper key={check.name} variant="outlined" sx={{ ...surface, p: 2 }}>
            <Stack direction="row" alignItems="center" spacing={1.5} flexWrap="wrap" useFlexGap>
              <Typography component="h4" variant="subtitle1" fontWeight={700}>
                {check.name}
              </Typography>
              <VerdictBadge verdict={check.verdict} />
            </Stack>
            <Typography color="text.secondary" sx={{ mt: 0.75 }}>{check.reason}</Typography>
            {!!Object.keys(check.measurements).length && <>
              <Divider sx={{ my: 1.5 }} />
              <Box component="dl" sx={{ m: 0, display: 'flex', flexWrap: 'wrap', gap: 2.5 }}>
                {Object.entries(check.measurements).map(([name, value]) => (
                  <Box key={name} sx={{ maxWidth: '100%', overflowWrap: 'anywhere' }}>
                    <Typography component="dt" variant="caption" color="text.secondary">{name}</Typography>
                    <Typography component="dd" fontWeight={650} sx={{ m: 0 }}>{String(value)}</Typography>
                  </Box>
                ))}
              </Box>
            </>}
          </Paper>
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
  const latest = runs.at(-1);
  if (!latest) return <Alert severity="info">No recorded runs yet.</Alert>;
  const selected = runs.find((run) => run.jobUid === selectedUid) ?? latest;

  return (
    <Stack spacing={2.5}>
      <Box component="section" aria-label="Latest recorded run" sx={{
        display: 'grid', gap: 1.5,
        gridTemplateColumns: { xs: '1fr', sm: '2fr 1fr 1fr' },
      }}>
        <SummaryCard label="Latest finished job">
          <Typography fontWeight={700} sx={{ overflowWrap: 'anywhere' }}>{latest.jobName}</Typography>
          <Typography variant="caption" color="text.secondary">{finishedLabel(latest.finishedAt)}</Typography>
        </SummaryCard>
        <SummaryCard label="Kubernetes result">
          <Typography fontWeight={700}>{latest.kubernetesOutcome}</Typography>
        </SummaryCard>
        <SummaryCard label="Output verdict">
          <VerdictBadge verdict={latest.verdict ?? 'Pending'} />
        </SummaryCard>
      </Box>
      <OutputTrend runs={runs} />
      <SectionBox title="Run history">
        <TableContainer component={Paper} variant="outlined" sx={surface}>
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
                    sx={{ textTransform: 'none', textAlign: 'start' }}
                  >
                    {run.jobName}
                  </Button>
                </TableCell>
                <TableCell>{finishedLabel(run.finishedAt)}</TableCell>
                <TableCell>{run.kubernetesOutcome}</TableCell>
                <TableCell><VerdictBadge verdict={run.verdict ?? 'Pending'} /></TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
        </TableContainer>
      </SectionBox>
      <CheckDetails run={selected} />
    </Stack>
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
      <Breadcrumbs aria-label="CronWitness navigation" sx={{ mb: 2 }}>
        <Button component={Link} to={witnessListUrl()} size="small" sx={{ textTransform: 'none' }}>
          Witnessed CronJobs
        </Button>
        <Typography variant="body2" color="text.secondary" aria-current="page">
          {namespace}/{name}
        </Typography>
      </Breadcrumbs>
      <RunHistory runs={resource.status?.runs ?? []} />
    </SectionBox>
  );
}
