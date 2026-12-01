"""Model `appointment` – phụ trách: Đỗ Ngọc Dân. Thiết kế theo ERD trong docs/ERD.md."""
from sqlalchemy import Column, DateTime, ForeignKey, Integer, Numeric, String
from sqlalchemy.orm import relationship

from app.core.database import Base


class Appointment(Base):
    __tablename__ = "appointments"

    appointment_id = Column(Integer, primary_key=True, index=True)

    customer_id = Column(Integer, ForeignKey("users.user_id"), nullable=False)
    barber_id = Column(Integer, ForeignKey("barbers.barber_id"), nullable=False)
    service_id = Column(Integer, ForeignKey("services.service_id"), nullable=False)

    appointment_date = Column(DateTime, nullable=False)
    status = Column(String(20), default="PENDING")
    total_price = Column(Numeric(10, 2), nullable=False)

    # Relationships
    customer = relationship("User", back_populates="appointments")
    barber = relationship("Barber", back_populates="appointments")
    service = relationship("Service", back_populates="appointments")
    invoice = relationship("Invoice", back_populates="appointment", uselist=False)
    review = relationship("Review", back_populates="appointment", uselist=False)
