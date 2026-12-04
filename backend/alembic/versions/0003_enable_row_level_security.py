"""Enable Row Level Security on all public tables

Revision ID: 0003
Revises: 0002
Create Date: 2026-11-24 15:45:00.000000

"""
from typing import Sequence, Union

from alembic import op

revision: str = "0003"
down_revision: Union[str, None] = "0002"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

PUBLIC_TABLES = [
    "products",
    "product_versions",
    "competitors",
    "competitor_analyses",
    "research_evidence",
    "research_runs",
    "validation_runs",
    "validation_results",
    "recommendations",
    "impact_events",
    "reports",
    "influencers",
    "projects",
    "alembic_version",
]


def upgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        for table in PUBLIC_TABLES:
            op.execute(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY;")


def downgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        for table in PUBLIC_TABLES:
            op.execute(f"ALTER TABLE {table} DISABLE ROW LEVEL SECURITY;")
