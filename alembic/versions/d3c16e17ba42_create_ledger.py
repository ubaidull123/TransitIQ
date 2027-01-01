"""Create the ledger on fresh installs and adopt tables created by V1 startup."""

from alembic import op
import sqlalchemy as sa

revision = "d3c16e17ba42"
down_revision = "2569200eacc7"


def upgrade() -> None:
    op.create_table(
        "shipment_exceptions",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("shipment_id", sa.String(255), nullable=False),
        sa.Column("source", sa.String(64), nullable=False),
        sa.Column("reported_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("carrier", sa.String(255), nullable=False),
        sa.Column("origin", sa.String(255), nullable=False),
        sa.Column("destination", sa.String(255), nullable=False),
        sa.Column("raw_text", sa.Text, nullable=False),
        sa.Column("meta_data", sa.JSON),
        if_not_exists=True,
    )
    for field in ("id", "shipment_id"):
        op.create_index(
            f"ix_shipment_exceptions_{field}", "shipment_exceptions", [field],
            unique=field == "shipment_id", if_not_exists=True,
        )


def downgrade() -> None:
    # The previous version owns this same table through create_all.
    # Preserve pre-existing tickets when returning to it.
    pass
