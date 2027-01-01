"""Create inventory for the capped founders offer (checkout stays disabled)."""
from alembic import op
import sqlalchemy as sa

revision = "a31d11e70008"
down_revision = "a31d11e70007"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "restaurant_founders_reservations",
        sa.Column("slot", sa.Integer, primary_key=True, autoincrement=False),
        sa.Column("owner_id", sa.String(128), nullable=False, unique=True),
        sa.Column("token", sa.String(64), nullable=False, unique=True),
        sa.Column("stripe_session_id", sa.String(128), nullable=True, unique=True),
        sa.Column("paid_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint("slot BETWEEN 1 AND 10", name="ck_founders_slot_range"),
    )


def downgrade():
    # Never erase allocations that could relate to an external payment.
    bind = op.get_bind()
    if bind.execute(sa.text(
        "SELECT 1 FROM restaurant_founders_reservations LIMIT 1"
    )).first():
        raise RuntimeError("Refusing to drop nonempty founders inventory")
    op.drop_table("restaurant_founders_reservations")
