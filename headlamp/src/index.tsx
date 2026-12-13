import {
  registerDetailsViewSection,
  registerRoute,
  registerSidebarEntry,
} from '@kinvolk/headlamp-plugin/lib';
import { SectionBox, Table } from '@kinvolk/headlamp-plugin/lib/CommonComponents';
import type { TableColumn } from '@kinvolk/headlamp-plugin/lib/CommonComponents';
import { Alert, LinearProgress, Typography } from '@mui/material';
import React from 'react';
import { Link } from 'react-router-dom';
import { CronJobPanel } from './cronJobPanel';
import { WitnessDetails } from './history';
import { witnessRows } from './model';
import type { WitnessRow } from './model';
import { witnessDetailsRoute, witnessDetailsUrl } from './routes';
import { Witness } from './witness';

const columns: TableColumn<WitnessRow>[] = [
  {
    header: 'CronJob',
    accessorKey: 'cronJob',
    Cell: ({ row: { original } }) => (
      <Link to={witnessDetailsUrl(original.namespace, original.name)}>{original.cronJob}</Link>
    ),
  },
  { header: 'Namespace', accessorKey: 'namespace' },
  { header: 'Witness', accessorKey: 'name' },
  { header: 'Latest verdict', accessorKey: 'verdict' },
];

function WitnessTable() {
  const [witnesses, error] = Witness.useList();
  if (error) {
    return <Alert severity="error">Could not load Witness resources.</Alert>;
  }
  if (!witnesses) {
    return <LinearProgress aria-label="Loading witnessed CronJobs" />;
  }
  if (!witnesses.length) {
    return <Typography>No Witness resources in this cluster.</Typography>;
  }
  return (
    <Table
      columns={columns}
      data={witnessRows(witnesses.map((witness) => witness.jsonData))}
      enableRowSelection={false}
    />
  );
}

function WitnessList() {
  return (
    <SectionBox title="Witnessed CronJobs">
      <WitnessTable />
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
