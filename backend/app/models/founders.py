from sqlalchemy import Column, Integer, String, DateTime, CheckConstraint
from ..core.database import Base


class FoundersReservation(Base):
    """Read-only mapping of the founders inventory table (migration a31d11e70008).

    Mutations go through app.services.founders_inventory's atomic SQL. The
    mapping exists so metadata-driven checks (e.g. account erasure, which fails
    closed on unmapped tables) know the table. owner_id is a restaurant
    account id; restaurant accounts are never auto-erased.
    """
    __tablename__ = 'restaurant_founders_reservations'
    __table_args__ = (CheckConstraint('slot BETWEEN 1 AND 10', name='ck_founders_slot_range'),)
    slot = Column(Integer, primary_key=True, autoincrement=False)
    owner_id = Column(String(128), nullable=False, unique=True)
    token = Column(String(64), nullable=False, unique=True)
    stripe_session_id = Column(String(128), nullable=True, unique=True)
    paid_at = Column(DateTime(timezone=True), nullable=True)
