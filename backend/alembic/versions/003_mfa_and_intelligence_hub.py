"""Add admin_mfa_configs and government_news tables.

Revision ID: 003_mfa_and_intelligence_hub
Revises: 002_high_security_auth
Create Date: 2026-12-29 20:22:00
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy import inspect

revision = "003_mfa_and_intelligence_hub"
down_revision = "002_high_security_auth"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = inspect(bind)
    tables = set(inspector.get_table_names())

    if "admin_mfa_configs" not in tables:
        op.create_table(
            "admin_mfa_configs",
            sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True),
            sa.Column(
                "user_id",
                sa.Uuid(as_uuid=True),
                sa.ForeignKey("users.id", ondelete="CASCADE"),
                nullable=False,
                unique=True,
            ),
            sa.Column("encrypted_secret", sa.Text(), nullable=False, server_default=""),
            sa.Column("pending_encrypted_secret", sa.Text(), nullable=True),
            sa.Column("is_enabled", sa.Boolean(), nullable=False, server_default=sa.text("false")),
            sa.Column("recovery_code_hashes", sa.JSON(), nullable=False),
            sa.Column("enrolled_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("last_verified_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )
        op.create_index("ix_admin_mfa_configs_user_id", "admin_mfa_configs", ["user_id"], unique=True)

    if "government_news" not in tables:
        op.create_table(
            "government_news",
            sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True),
            sa.Column("headline", sa.String(length=300), nullable=False),
            sa.Column("summary", sa.Text(), nullable=False, server_default=""),
            sa.Column("details", sa.Text(), nullable=False, server_default=""),
            sa.Column("category", sa.String(length=64), nullable=False, server_default="welfare"),
            sa.Column("jurisdiction_scope", sa.String(length=24), nullable=False, server_default="national"),
            sa.Column("state_code", sa.String(length=10), nullable=True),
            sa.Column("department", sa.String(length=160), nullable=False, server_default="Central Ministry"),
            sa.Column("published_date", sa.DateTime(timezone=True), nullable=True),
            sa.Column("effective_date", sa.DateTime(timezone=True), nullable=True),
            sa.Column("source_name", sa.String(length=160), nullable=False),
            sa.Column("source_url", sa.String(length=500), nullable=False),
            sa.Column("content_hash", sa.String(length=64), nullable=False, unique=True),
            sa.Column("verification_status", sa.String(length=32), nullable=False, server_default="level_2_pending"),
            sa.Column("related_scheme_slug", sa.String(length=160), nullable=True),
            sa.Column("reviewed_by", sa.Uuid(as_uuid=True), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )
        op.create_index("ix_government_news_category", "government_news", ["category"])
        op.create_index("ix_government_news_jurisdiction_scope", "government_news", ["jurisdiction_scope"])
        op.create_index("ix_government_news_state_code", "government_news", ["state_code"])
        op.create_index("ix_government_news_published_date", "government_news", ["published_date"])
        op.create_index("ix_government_news_content_hash", "government_news", ["content_hash"], unique=True)
        op.create_index("ix_government_news_verification_status", "government_news", ["verification_status"])
        op.create_index("ix_government_news_created_at", "government_news", ["created_at"])


def downgrade() -> None:
    bind = op.get_bind()
    inspector = inspect(bind)
    tables = set(inspector.get_table_names())
    if "government_news" in tables:
        op.drop_table("government_news")
    if "admin_mfa_configs" in tables:
        op.drop_table("admin_mfa_configs")
