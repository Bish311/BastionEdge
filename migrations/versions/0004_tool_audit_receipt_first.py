from alembic import op

revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None

CONSTRAINT = "tool_audit_logs_node_id_fkey"


def upgrade() -> None:
    op.drop_constraint(CONSTRAINT, "tool_audit_logs", type_="foreignkey")


def downgrade() -> None:
    op.create_foreign_key(
        CONSTRAINT, "tool_audit_logs", "attack_nodes", ["node_id"], ["id"]
    )
