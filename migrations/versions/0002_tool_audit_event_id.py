import sqlalchemy as sa
from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None

INDEX = "ix_tool_audit_logs_event_id"


def upgrade() -> None:
    op.add_column("tool_audit_logs", sa.Column("event_id", sa.BigInteger))
    op.create_index(INDEX, "tool_audit_logs", ["event_id"])


def downgrade() -> None:
    op.drop_index(INDEX, table_name="tool_audit_logs")
    op.drop_column("tool_audit_logs", "event_id")
