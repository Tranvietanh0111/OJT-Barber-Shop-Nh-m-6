"""Model schedule – phụ trách: Đỗ Ngọc Dân.
Thiết kế theo ERD trong docs/ERD.md.
"""

from sqlalchemy import Column, Integer, Time, Boolean, ForeignKey, Date
from sqlalchemy.orm import relationship

from app.core.database import Base


class Schedule(Base):
    __tablename__ = "schedules"

    schedule_id = Column(Integer, primary_key=True, index=True)

    barber_id = Column(
        Integer,
        ForeignKey("barbers.barber_id"),
        nullable=False
    )

    work_date = Column(Date, nullable=False)
    start_time = Column(Time, nullable=False)
    end_time = Column(Time, nullable=False)

    is_available = Column(Boolean, default=True)

    # Quan hệ với Barber
    barber = relationship("Barber", back_populates="schedules")