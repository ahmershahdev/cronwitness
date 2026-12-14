import type { DetailsViewSectionProps } from '@kinvolk/headlamp-plugin/lib';
import { SectionBox } from '@kinvolk/headlamp-plugin/lib/CommonComponents';
import { Alert, LinearProgress, List, ListItem, ListItemText, Typography } from '@mui/material';
import React from 'react';
import { Link } from 'react-router-dom';
import { cronJobWitnessRows } from './model';
import { VerdictBadge } from './presentation';
import { witnessDetailsUrl } from './routes';
import { Witness } from './witness';

function CronJobWitnesses({
  namespace,
  cronJob,
  cluster,
}: {
  namespace: string;
  cronJob: string;
  cluster: string;
}) {
  const [witnesses, error] = Witness.useList({ namespace, cluster });
  if (error) return <Alert severity="error">Could not read Witness resources.</Alert>;
  if (!witnesses) return <LinearProgress aria-label="Loading CronJob witnesses" />;
  const rows = cronJobWitnessRows(
    witnesses.map((witness) => witness.jsonData),
    namespace,
    cronJob
  );
  if (!rows.length) return <Typography>No Witness configured for this CronJob.</Typography>;

  return (
    <List dense disablePadding>
      {rows.map((row) => (
        <ListItem key={row.uid} disableGutters>
          <ListItemText
            primary={<Link to={witnessDetailsUrl(namespace, row.name, cluster)}>{row.name}</Link>}
          />
          <VerdictBadge verdict={row.verdict} />
        </ListItem>
      ))}
    </List>
  );
}

export function CronJobPanel({ resource }: DetailsViewSectionProps) {
  const { name, namespace } = resource.metadata;
  if (resource.kind !== 'CronJob' || !namespace) return null;
  return (
    <SectionBox title="CronWitness">
      <CronJobWitnesses namespace={namespace} cronJob={name} cluster={resource.cluster} />
    </SectionBox>
  );
}
