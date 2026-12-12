from alembic import op


revision = "0003_alignment_scoring"
down_revision = "0002_report_rules"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Scoring is computed in application code and stored in existing 0-1 float fields.
    pass


def downgrade() -> None:
    pass
