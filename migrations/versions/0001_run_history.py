from alembic import op
from sqlalchemy import Column, DateTime, Text
from sqlalchemy.dialects.postgresql import JSONB

revision = "0001_run_history"
down_revision = None


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS timescaledb")
    op.create_table(
        "witness_runs",
        Column("witness_uid", Text, primary_key=True),
        Column("finished_at", DateTime(timezone=True), primary_key=True),
        Column("job_uid", Text, primary_key=True),
        Column("namespace", Text, nullable=False),
        Column("witness_name", Text, nullable=False),
        Column("cron_job_name", Text, nullable=False),
        Column("cron_job_uid", Text, nullable=False),
        Column("result", JSONB, nullable=False),
    )
    op.execute("SELECT create_hypertable('witness_runs', by_range('finished_at'))")
    op.execute("SELECT add_retention_policy('witness_runs', drop_after => INTERVAL '90 days')")


def downgrade() -> None:
    op.execute("SELECT remove_retention_policy('witness_runs', if_exists => TRUE)")
    op.drop_table("witness_runs")
