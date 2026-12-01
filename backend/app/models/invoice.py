"""Model invoice – thiết kế theo ERD trong docs/ERD.md (lưu đầy đủ chi tiết hóa đơn trên MySQL)."""

from sqlalchemy import Column, DateTime, ForeignKey, Integer, Numeric, String, Text, text
from sqlalchemy.orm import relationship

from app.core.database import Base


class Invoice(Base):
    __tablename__ = "invoices"

    invoice_id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    invoice_code = Column(String(30), unique=True, nullable=True)

    appointment_id = Column(Integer, ForeignKey("appointments.appointment_id"), unique=True, nullable=True)
    appointment_code = Column(String(30), nullable=True)
    customer_id = Column(Integer, ForeignKey("users.user_id"), nullable=True)

    customer_name = Column(String(100), nullable=True)
    customer_phone = Column(String(20), nullable=True)
    barber_name = Column(String(100), nullable=True)

    subtotal = Column(Numeric(12, 2), nullable=False, default=0)
    discount = Column(Numeric(12, 2), nullable=False, default=0)
    total_amount = Column(Numeric(12, 2), nullable=False, default=0)
    payment_method = Column(String(30), default="transfer")
    payment_status = Column(String(20), default="paid")
    notes = Column(Text, nullable=True)
    items_json = Column(Text, nullable=True)
    created_at = Column(DateTime, server_default=text("CURRENT_TIMESTAMP"))

    # Relationships
    appointment = relationship("Appointment", back_populates="invoice")
    customer = relationship("User", back_populates="invoices")
