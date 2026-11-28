"""Initial JanAdhikar schema (all 28 tables)

Revision ID: 001_initial_schema
Revises:
Create Date: 2026-11-28 00:00:00
"""

from alembic import op
from app.core.database import Base
import app.models  # noqa: F401

revision = "001_initial_schema"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    Base.metadata.create_all(bind=bind)


def downgrade() -> None:
    bind = op.get_bind()
    Base.metadata.drop_all(bind=bind)
