"""Model barber – thiết kế theo ERD trong docs/ERD.md (lưu đầy đủ hồ sơ Barber trên MySQL)."""

from sqlalchemy import Column, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship

from app.core.database import Base


class Barber(Base):
    __tablename__ = "barbers"

    barber_id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    user_id = Column(
        Integer,
        ForeignKey("users.user_id", ondelete="CASCADE"),
        unique=True,
        nullable=True,
    )

    full_name = Column(String(100), nullable=False)
    phone = Column(String(20), unique=True, nullable=True)
    email = Column(String(120), nullable=True)
    experience = Column(Integer, default=0)
    status = Column(String(20), default="available")
    bio = Column(Text, nullable=True)
    avatar = Column(String(255), nullable=True)
    specialties = Column(String(255), nullable=True)
    service_ids = Column(String(255), nullable=True)
    shift = Column(String(50), default="08:30 - 17:30")
    commission_rate = Column(Integer, default=35)
    monthly_revenue = Column(Integer, default=0)
    completed_orders = Column(Integer, default=0)
    rating = Column(Float, default=5.0)

    user = relationship("User", back_populates="barber")

    schedules = relationship(
        "Schedule",
        back_populates="barber",
        cascade="all, delete-orphan",
    )

    appointments = relationship("Appointment", back_populates="barber")

    reviews = relationship("Review", back_populates="barber")
