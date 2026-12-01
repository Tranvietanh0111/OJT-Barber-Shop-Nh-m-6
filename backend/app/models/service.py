"""Model service – phụ trách: Đỗ Ngọc Dân.
Thiết kế theo ERD trong docs/ERD.md.
"""

from sqlalchemy import Boolean, Column, Integer, Numeric, String, Text
from sqlalchemy.orm import relationship

from app.core.database import Base


class Service(Base):
    __tablename__ = "services"

    service_id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    description = Column(Text)
    price = Column(Numeric(10, 2), nullable=False)
    duration = Column(Integer, nullable=False)
    is_active = Column(Boolean, nullable=False, default=True, server_default="1")

    # Quan hệ 1-N với Appointment
    appointments = relationship("Appointment", back_populates="service")
