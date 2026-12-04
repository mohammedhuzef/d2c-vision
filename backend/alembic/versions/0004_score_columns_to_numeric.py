"""Change score and percentage columns to NUMERIC(6, 2)

Revision ID: 0004
Revises: 0003
Create Date: 2026-11-24 16:10:00.000000

"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0004"
down_revision: Union[str, None] = "0003"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        op.execute("ALTER TABLE validation_runs ALTER COLUMN readiness_score TYPE NUMERIC(6, 2) USING readiness_score::numeric(6, 2);")
        op.execute("ALTER TABLE validation_results ALTER COLUMN score TYPE NUMERIC(6, 2) USING score::numeric(6, 2);")
        op.execute("ALTER TABLE influencers ALTER COLUMN engagement_rate TYPE NUMERIC(6, 2) USING engagement_rate::numeric(6, 2);")
        op.execute("ALTER TABLE projects ALTER COLUMN viability_score TYPE NUMERIC(6, 2) USING viability_score::numeric(6, 2);")
        op.execute("ALTER TABLE projects ALTER COLUMN margin TYPE NUMERIC(6, 2) USING margin::numeric(6, 2);")
    else:
        with op.batch_alter_table("validation_runs") as batch_op:
            batch_op.alter_column("readiness_score", type_=sa.Numeric(6, 2))
        with op.batch_alter_table("validation_results") as batch_op:
            batch_op.alter_column("score", type_=sa.Numeric(6, 2))
        with op.batch_alter_table("influencers") as batch_op:
            batch_op.alter_column("engagement_rate", type_=sa.Numeric(6, 2))
        with op.batch_alter_table("projects") as batch_op:
            batch_op.alter_column("viability_score", type_=sa.Numeric(6, 2))
            batch_op.alter_column("margin", type_=sa.Numeric(6, 2))
        # In SQLite, batch_alter_table recreates the table, which drops triggers on validation_runs
        op.execute(
            """
            CREATE TRIGGER IF NOT EXISTS trg_immutable_validation_runs_update
            BEFORE UPDATE ON validation_runs
            BEGIN
                SELECT RAISE(ABORT, 'validation_runs rows are immutable and cannot be updated');
            END;
            """
        )
        op.execute(
            """
            CREATE TRIGGER IF NOT EXISTS trg_immutable_validation_runs_delete
            BEFORE DELETE ON validation_runs
            BEGIN
                SELECT RAISE(ABORT, 'validation_runs rows are immutable and cannot be deleted');
            END;
            """
        )


def downgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        op.execute("ALTER TABLE validation_runs ALTER COLUMN readiness_score TYPE NUMERIC(5, 2) USING readiness_score::numeric(5, 2);")
        op.execute("ALTER TABLE validation_results ALTER COLUMN score TYPE NUMERIC(5, 2) USING score::numeric(5, 2);")
        op.execute("ALTER TABLE influencers ALTER COLUMN engagement_rate TYPE DOUBLE PRECISION USING engagement_rate::double precision;")
        op.execute("ALTER TABLE projects ALTER COLUMN viability_score TYPE INTEGER USING round(viability_score)::integer;")
        op.execute("ALTER TABLE projects ALTER COLUMN margin TYPE DOUBLE PRECISION USING margin::double precision;")
    else:
        with op.batch_alter_table("validation_runs") as batch_op:
            batch_op.alter_column("readiness_score", type_=sa.Numeric(5, 2))
        with op.batch_alter_table("validation_results") as batch_op:
            batch_op.alter_column("score", type_=sa.Numeric(5, 2))
        with op.batch_alter_table("influencers") as batch_op:
            batch_op.alter_column("engagement_rate", type_=sa.Float())
        with op.batch_alter_table("projects") as batch_op:
            batch_op.alter_column("viability_score", type_=sa.Integer())
            batch_op.alter_column("margin", type_=sa.Float())
