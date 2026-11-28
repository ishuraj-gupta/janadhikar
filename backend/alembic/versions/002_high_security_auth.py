"""Add high-security multi-factor authentication, OTP challenges, sessions & security events.

Revision ID: 002_high_security_auth
Revises: 001_initial_schema
Create Date: 2026-11-28 19:00:00
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy import inspect

revision = "002_high_security_auth"
down_revision = "001_initial_schema"
branch_labels = None
depends_on = None


def _existing_columns(inspector, table_name: str) -> set[str]:
    return {col["name"] for col in inspector.get_columns(table_name)}


def _existing_indexes(inspector, table_name: str) -> set[str]:
    return {idx["name"] for idx in inspector.get_indexes(table_name)}


def upgrade() -> None:
    bind = op.get_bind()
    inspector = inspect(bind)
    tables = set(inspector.get_table_names())

    if "users" in tables:
        cols = _existing_columns(inspector, "users")
        idxs = _existing_indexes(inspector, "users")

        with op.batch_alter_table("users") as batch_op:
            if "email_verified" not in cols:
                batch_op.add_column(sa.Column("email_verified", sa.Boolean(), nullable=False, server_default=sa.text("false")))
            if "phone_number" not in cols:
                batch_op.add_column(sa.Column("phone_number", sa.String(length=24), nullable=True))
            if "phone_verified" not in cols:
                batch_op.add_column(sa.Column("phone_verified", sa.Boolean(), nullable=False, server_default=sa.text("false")))
            if "authentication_provider" not in cols:
                batch_op.add_column(
                    sa.Column("authentication_provider", sa.String(length=32), nullable=False, server_default="password")
                )
            if "google_sub" not in cols:
                batch_op.add_column(sa.Column("google_sub", sa.String(length=128), nullable=True))
            if "account_status" not in cols:
                batch_op.add_column(
                    sa.Column("account_status", sa.String(length=32), nullable=False, server_default="active")
                )
            if "failed_login_attempts" not in cols:
                batch_op.add_column(sa.Column("failed_login_attempts", sa.Integer(), nullable=False, server_default="0"))
            if "locked_until" not in cols:
                batch_op.add_column(sa.Column("locked_until", sa.DateTime(timezone=True), nullable=True))
            if "session_version" not in cols:
                batch_op.add_column(sa.Column("session_version", sa.Integer(), nullable=False, server_default="1"))
            if "last_login" not in cols:
                batch_op.add_column(sa.Column("last_login", sa.DateTime(timezone=True), nullable=True))
            if "password_changed_at" not in cols:
                batch_op.add_column(sa.Column("password_changed_at", sa.DateTime(timezone=True), nullable=True))

            batch_op.alter_column("password_hash", existing_type=sa.String(length=255), nullable=True)

        if "ix_users_phone_number" not in idxs:
            op.create_index("ix_users_phone_number", "users", ["phone_number"], unique=True)
        if "ix_users_google_sub" not in idxs:
            op.create_index("ix_users_google_sub", "users", ["google_sub"], unique=True)
        if "ix_users_account_status" not in idxs:
            op.create_index("ix_users_account_status", "users", ["account_status"], unique=False)

        # Backfill previously active users so existing seeded/admin accounts remain usable
        op.execute(
            sa.text(
                "UPDATE users SET email_verified = true, account_status = 'active' "
                "WHERE is_active = true AND account_status = 'active'"
            )
        )

    if "otp_challenges" not in tables:
        op.create_table(
            "otp_challenges",
            sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True),
            sa.Column("user_id", sa.Uuid(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=True),
            sa.Column("flow_token_hash", sa.String(length=64), nullable=False),
            sa.Column("purpose", sa.String(length=40), nullable=False),
            sa.Column("channel", sa.String(length=16), nullable=False),
            sa.Column("target_value", sa.String(length=255), nullable=False),
            sa.Column("target_hash", sa.String(length=64), nullable=False),
            sa.Column("otp_hash", sa.String(length=64), nullable=False),
            sa.Column("otp_salt", sa.String(length=32), nullable=False),
            sa.Column("attempts", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("max_attempts", sa.Integer(), nullable=False, server_default="5"),
            sa.Column("resend_available_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("consumed_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("invalidated_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("metadata_json", sa.JSON(), nullable=False),
            sa.Column("ip_hash", sa.String(length=64), nullable=False, server_default=""),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        )
        op.create_index("ix_otp_challenges_user_id", "otp_challenges", ["user_id"])
        op.create_index("ix_otp_challenges_flow_token_hash", "otp_challenges", ["flow_token_hash"])
        op.create_index("ix_otp_challenges_purpose", "otp_challenges", ["purpose"])
        op.create_index("ix_otp_challenges_target_hash", "otp_challenges", ["target_hash"])
        op.create_index("ix_otp_challenges_expires_at", "otp_challenges", ["expires_at"])

    if "user_sessions" not in tables:
        op.create_table(
            "user_sessions",
            sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True),
            sa.Column("user_id", sa.Uuid(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
            sa.Column("refresh_token_hash", sa.String(length=64), nullable=False),
            sa.Column("remember_me", sa.Boolean(), nullable=False, server_default=sa.text("false")),
            sa.Column("auth_method", sa.String(length=32), nullable=False, server_default="email_otp"),
            sa.Column("user_agent_hash", sa.String(length=64), nullable=False, server_default=""),
            sa.Column("ip_hash", sa.String(length=64), nullable=False, server_default=""),
            sa.Column("last_auth_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("last_seen_at", sa.DateTime(timezone=True), nullable=False),
        )
        op.create_index("ix_user_sessions_user_id", "user_sessions", ["user_id"])
        op.create_index("ix_user_sessions_refresh_token_hash", "user_sessions", ["refresh_token_hash"], unique=True)
        op.create_index("ix_user_sessions_expires_at", "user_sessions", ["expires_at"])

    if "security_events" not in tables:
        op.create_table(
            "security_events",
            sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True),
            sa.Column("user_id", sa.Uuid(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=True),
            sa.Column("event_type", sa.String(length=64), nullable=False),
            sa.Column("channel", sa.String(length=16), nullable=True),
            sa.Column("outcome", sa.String(length=24), nullable=False, server_default="success"),
            sa.Column("details_json", sa.JSON(), nullable=False),
            sa.Column("ip_hash", sa.String(length=64), nullable=False, server_default=""),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        )
        op.create_index("ix_security_events_user_id", "security_events", ["user_id"])
        op.create_index("ix_security_events_event_type", "security_events", ["event_type"])
        op.create_index("ix_security_events_created_at", "security_events", ["created_at"])


def downgrade() -> None:
    bind = op.get_bind()
    inspector = inspect(bind)
    tables = set(inspector.get_table_names())
    if "security_events" in tables:
        op.drop_table("security_events")
    if "user_sessions" in tables:
        op.drop_table("user_sessions")
    if "otp_challenges" in tables:
        op.drop_table("otp_challenges")
