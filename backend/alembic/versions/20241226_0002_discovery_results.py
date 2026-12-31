"""Store general evidence-backed discovery candidates."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision = "003"
down_revision = "002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "discovery_results",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "search_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("searches.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "source_document_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("source_documents.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("target_type", sa.String(100), nullable=False),
        sa.Column("label", sa.String(500), nullable=False),
        sa.Column("summary", sa.Text()),
        sa.Column("source_url", sa.Text(), nullable=False),
        sa.Column("match_score", sa.DECIMAL(5, 4)),
        sa.Column("evidence", sa.JSON(), nullable=False, server_default=sa.text("'{}'")),
        sa.Column("public_contacts", sa.JSON(), nullable=False, server_default=sa.text("'[]'")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.UniqueConstraint(
            "search_id",
            "source_document_id",
            name="uq_discovery_result_search_document",
        ),
    )
    op.create_index("ix_discovery_results_search_id", "discovery_results", ["search_id"])


def downgrade() -> None:
    op.drop_index("ix_discovery_results_search_id", table_name="discovery_results")
    op.drop_table("discovery_results")
