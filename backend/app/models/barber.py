"""Model barber – phụ trách: Đỗ Ngọc Dân / Vũ Quốc Khánh.
Thiết kế theo ERD trong docs/ERD.md.
"""

from sqlalchemy import Column, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship

from app.core.database import Base


class Barber(Base):
    __tablename__ = "barbers"

    barber_id = Column(Integer, primary_key=True, index=True)
    user_id = Column(
        Integer,
        ForeignKey("users.user_id"),
        unique=True,
        nullable=True
    )

    full_name = Column(String(100), nullable=False)
    phone = Column(String(20), unique=True, nullable=True)
    experience = Column(Integer, default=0)
    status = Column(String(20), default="ACTIVE")
    bio = Column(Text, nullable=True)
    avatar = Column(String(255), nullable=True)
    specialties = Column(String(255), nullable=True)
    service_ids = Column(String(255), nullable=True)

    # Quan hệ với User
    user = relationship("User", back_populates="barber")

    # Quan hệ với Schedule
    schedules = relationship("Schedule", back_populates="barber")

    # Quan hệ với Appointment
    appointments = relationship("Appointment", back_populates="barber")

    # Quan hệ với Review
    reviews = relationship("Review", back_populates="barber")