"""Model user – thiết kế theo ERD trong docs/ERD.md (hỗ trợ đầy đủ Auth + Admin CRUD trên MySQL)."""

from sqlalchemy import Column, DateTime, ForeignKey, Integer, String, text
from sqlalchemy.orm import relationship

from app.core.database import Base


class User(Base):
    __tablename__ = "users"

    user_id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    username = Column(String(80), unique=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    full_name = Column(String(100))
    email = Column(String(120), unique=True)
    phone = Column(String(20))
    role_id = Column(Integer, ForeignKey("roles.role_id"))
    status = Column(String(20), default="active", nullable=False)
    created_at = Column(DateTime, server_default=text("CURRENT_TIMESTAMP"))

    role = relationship("Role", back_populates="users")

    barber = relationship(
        "Barber",
        back_populates="user",
        uselist=False,
        cascade="all, delete-orphan",
    )
    customer_profile = relationship("CustomerProfile", back_populates="user", uselist=False)

    appointments = relationship("Appointment", back_populates="customer")
    invoices = relationship("Invoice", back_populates="customer")
    reviews = relationship("Review", back_populates="customer")
