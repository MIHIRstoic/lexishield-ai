from alembic import op
import sqlalchemy as sa


revision = "0002_report_rules"
down_revision = "0001_contracts_clauses_risks"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    if "rules" not in inspector.get_table_names():
        op.create_table(
            "rules",
            sa.Column("id", sa.String(), nullable=False),
            sa.Column("category", sa.String(), nullable=False),
            sa.Column("patterns", sa.JSON(), nullable=False),
            sa.Column("condition", sa.Text(), nullable=True),
            sa.Column("weight", sa.Float(), nullable=False),
            sa.Column("explanation", sa.Text(), nullable=False),
            sa.Column("recommendation", sa.Text(), nullable=False),
            sa.PrimaryKeyConstraint("id"),
        )
        op.create_index("ix_rules_category", "rules", ["category"], unique=False)
    risk_columns = {column["name"] for column in inspector.get_columns("risks")}
    if "rule_id" not in risk_columns:
        with op.batch_alter_table("risks") as batch_op:
            batch_op.add_column(sa.Column("rule_id", sa.String(), nullable=True))
            batch_op.create_foreign_key("fk_risks_rule_id_rules", "rules", ["rule_id"], ["id"], ondelete="SET NULL")


def downgrade() -> None:
    with op.batch_alter_table("risks") as batch_op:
        batch_op.drop_constraint("fk_risks_rule_id_rules", type_="foreignkey")
        batch_op.drop_column("rule_id")
    op.drop_index("ix_rules_category", table_name="rules")
    op.drop_table("rules")
