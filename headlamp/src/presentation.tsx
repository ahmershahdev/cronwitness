import { alpha, Chip, Paper, Stack, Typography } from '@mui/material';
import React from 'react';
import type { WitnessRow } from './model';

const verdictColor = {
  Confirmed: 'success',
  Doubtful: 'warning',
  Contradicted: 'error',
  Unverified: 'warning',
  Pending: 'default',
  'No runs': 'default',
} as const;

export const surface = {
  borderRadius: 3,
  borderColor: 'divider',
  bgcolor: 'background.paper',
} as const;

export function VerdictBadge({ verdict }: { verdict: WitnessRow['verdict'] }) {
  return (
    <Chip
      label={verdict}
      color={verdictColor[verdict]}
      size="small"
      variant="outlined"
      sx={{ fontWeight: 650, minHeight: 26 }}
    />
  );
}

export function SummaryCard({ label, children }: React.PropsWithChildren<{ label: string }>) {
  return (
    <Paper
      variant="outlined"
      sx={(theme) => ({
        ...surface,
        p: 2.25,
        minWidth: 0,
        backgroundImage: `linear-gradient(155deg, ${alpha(
          theme.palette.primary.main,
          0.065
        )}, transparent 72%)`,
      })}
    >
      <Stack spacing={0.75}>
        <Typography variant="body2" color="text.secondary" fontWeight={600}>
          {label}
        </Typography>
        <div>{children}</div>
      </Stack>
    </Paper>
  );
}
