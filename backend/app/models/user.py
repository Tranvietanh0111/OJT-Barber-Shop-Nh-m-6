"""Model user – phụ trách: Đỗ Ngọc Dân.
Thiết kế theo ERD trong docs/ERD.md.
"""

from sqlalchemy import Column, ForeignKey, Integer, String
from sqlalchemy.orm import relationship

from app.core.database import Base


class User(Base):
    __tablename__ = "users"

    user_id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    full_name = Column(String(100))
    email = Column(String(100), unique=True)
    phone = Column(String(20))
    role_id = Column(Integer, ForeignKey("roles.role_id"))

    # Quan hệ với Role
    role = relationship("Role", back_populates="users")

    # Quan hệ 1-1 với Barber
    barber = relationship("Barber", back_populates="user", uselist=False)

    # Quan hệ 1-N với Appointment, Invoice và Review (vai trò khách hàng)
    appointments = relationship("Appointment", back_populates="customer")
    invoices = relationship("Invoice", back_populates="customer")
    reviews = relationship("Review", back_populates="customer")
