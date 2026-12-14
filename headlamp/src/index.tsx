import {
  registerDetailsViewSection,
  registerRoute,
  registerSidebarEntry,
} from '@kinvolk/headlamp-plugin/lib';
import { SectionBox, Table } from '@kinvolk/headlamp-plugin/lib/CommonComponents';
import type { TableColumn } from '@kinvolk/headlamp-plugin/lib/CommonComponents';
import {
  Alert,
  Box,
  Button,
  LinearProgress,
  MenuItem,
  Paper,
  Stack,
  TextField,
  Typography,
  useMediaQuery,
  useTheme,
} from '@mui/material';
import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import { CronJobPanel } from './cronJobPanel';
import { WitnessDetails } from './history';
import { filterWitnessRows, witnessRows } from './model';
import type { WitnessRow } from './model';
import { SummaryCard, surface, VerdictBadge } from './presentation';
import { witnessDetailsRoute, witnessDetailsUrl, witnessListRoute } from './routes';
import { Witness } from './witness';

const verdicts = ['Confirmed', 'Doubtful', 'Contradicted', 'Unverified', 'Pending', 'No runs'] as const;
const jobColumn: TableColumn<WitnessRow> = {
  header: 'CronJob',
  accessorKey: 'cronJob',
  Cell: ({ row: { original } }) => (
    <Button
      component={Link}
      to={witnessDetailsUrl(original.namespace, original.name)}
      variant="text"
      size="small"
      sx={{ textTransform: 'none', textAlign: 'start', overflowWrap: 'anywhere' }}
    >
      <Box component="span">
        {original.cronJob}
        <Typography component="span" variant="caption" color="text.secondary"
          sx={{ display: { xs: 'block', sm: 'none' } }}>
          {original.namespace}/{original.name}
        </Typography>
      </Box>
    </Button>
  ),
};
const verdictColumn: TableColumn<WitnessRow> = {
  header: 'Latest verdict',
  accessorKey: 'verdict',
  Cell: ({ row: { original } }) => <VerdictBadge verdict={original.verdict} />,
};
const compactColumns = [jobColumn, verdictColumn];
const columns: TableColumn<WitnessRow>[] = [
  jobColumn,
  { header: 'Namespace', accessorKey: 'namespace' },
  { header: 'Witness', accessorKey: 'name' },
  verdictColumn,
];

function WitnessOverview({ rows }: { rows: WitnessRow[] }) {
  const compact = useMediaQuery(useTheme().breakpoints.down('sm'));
  const [query, setQuery] = useState('');
  const [verdict, setVerdict] = useState('');
  const visible = filterWitnessRows(rows, query, verdict);
  const confirmed = rows.filter((row) => row.verdict === 'Confirmed').length;
  const awaiting = rows.filter((row) => row.verdict === 'Pending' || row.verdict === 'No runs').length;
  const totals = [
    { label: 'Witnesses', count: rows.length, color: 'text.primary' },
    { label: 'Confirmed', count: confirmed, color: 'success.main' },
    { label: 'Needs attention', count: rows.length - confirmed - awaiting, color: 'warning.main' },
    { label: 'Awaiting result', count: awaiting, color: 'text.secondary' },
  ];

  return (
    <Stack spacing={2.5}>
      <Typography color="text.secondary">
        Check the latest output verdict for each watched CronJob.
      </Typography>
      <Box
        component="section"
        aria-label="Witness overview"
        sx={{
          display: 'grid',
          gap: 1.5,
          gridTemplateColumns: { xs: 'repeat(2, minmax(0, 1fr))', md: 'repeat(4, minmax(0, 1fr))' },
        }}
      >
        {totals.map(({ label, count, color }) => (
          <SummaryCard key={label} label={label}>
            <Typography
              variant="h4"
              component="div"
              color={color}
              fontWeight={700}
              sx={{ fontVariantNumeric: 'tabular-nums' }}
            >
              {count}
            </Typography>
          </SummaryCard>
        ))}
      </Box>
      <Paper variant="outlined" sx={{ ...surface, overflow: 'hidden' }}>
        <Stack
          direction={{ xs: 'column', sm: 'row' }}
          spacing={1.5}
          sx={{ p: 2, borderBottom: 1, borderColor: 'divider' }}
        >
          <TextField
            size="small"
            fullWidth
            label="Search witnessed CronJobs"
            value={query}
            onChange={(event) => setQuery(event.target.value)}
          />
          <TextField
            select
            size="small"
            label="Output verdict"
            value={verdict}
            onChange={(event) => setVerdict(event.target.value)}
            sx={{ minWidth: { sm: 180 } }}
          >
            <MenuItem value="">All verdicts</MenuItem>
            {verdicts.map((value) => (
              <MenuItem key={value} value={value}>
                {value}
              </MenuItem>
            ))}
          </TextField>
        </Stack>
        {!visible.length ? (
          <Stack spacing={1} alignItems="flex-start" sx={{ p: 2.5 }}>
            <Typography role="status">No witnessed CronJobs match these filters.</Typography>
            <Button
              onClick={() => {
                setQuery('');
                setVerdict('');
              }}
            >
              Clear filters
            </Button>
          </Stack>
        ) : (
          <Table
            columns={compact ? compactColumns : columns}
            data={visible}
            enableRowSelection={false}
            enableGlobalFilter={false}
            enableColumnFilters={false}
          />
        )}
      </Paper>
    </Stack>
  );
}

function WitnessListContent() {
  const [witnesses, error] = Witness.useList();
  if (error) return <Alert severity="error">Could not load Witness resources.</Alert>;
  if (!witnesses) return <LinearProgress aria-label="Loading witnessed CronJobs" />;
  if (!witnesses.length) {
    return (
      <Alert severity="info">
        No Witness resources are visible. Create a Witness to start checking a CronJob.
      </Alert>
    );
  }
  return <WitnessOverview rows={witnessRows(witnesses.map((witness) => witness.jsonData))} />;
}

function WitnessList() {
  return (
    <SectionBox title="Witnessed CronJobs">
      <WitnessListContent />
    </SectionBox>
  );
}

registerSidebarEntry({
  parent: null,
  name: 'cronwitness',
  label: 'CronWitness',
  url: '/cronwitness',
  icon: 'mdi:clipboard-check-outline',
});
registerRoute({
  path: '/cronwitness',
  name: witnessListRoute,
  sidebar: 'cronwitness',
  exact: true,
  component: WitnessList,
});
registerRoute({
  path: '/cronwitness/:namespace/:name',
  name: witnessDetailsRoute,
  sidebar: 'cronwitness',
  component: WitnessDetails,
});
registerDetailsViewSection(CronJobPanel);
