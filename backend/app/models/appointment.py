"""Model `appointment` – thiết kế theo ERD trong docs/ERD.md (hỗ trợ cả khách có tài khoản lẫn khách vãng lai)."""
from sqlalchemy import Column, DateTime, ForeignKey, Integer, Numeric, String, Text
from sqlalchemy.orm import relationship

from app.core.database import Base


class Appointment(Base):
    __tablename__ = "appointments"

    appointment_id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    code = Column(String(30), unique=True, nullable=True)

    customer_id = Column(Integer, ForeignKey("users.user_id"), nullable=True)
    barber_id = Column(
        Integer,
        ForeignKey("barbers.barber_id", ondelete="SET NULL"),
        nullable=True,
    )
    service_id = Column(Integer, ForeignKey("services.service_id"), nullable=True)

    customer_name = Column(String(100), nullable=True)
    customer_phone = Column(String(20), nullable=True)
    barber_name = Column(String(100), nullable=True)
    service_name = Column(String(150), nullable=True)

    appointment_date = Column(DateTime, nullable=False)
    status = Column(String(20), default="pending")
    total_price = Column(Numeric(12, 2), nullable=False, default=0)
    notes = Column(Text, nullable=True)

    customer = relationship("User", back_populates="appointments")
    barber = relationship("Barber", back_populates="appointments")
    service = relationship("Service", back_populates="appointments")
    invoice = relationship("Invoice", back_populates="appointment", uselist=False)
    review = relationship("Review", back_populates="appointment", uselist=False)
