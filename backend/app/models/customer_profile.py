"""Thông tin hồ sơ mở rộng của khách hàng."""

from sqlalchemy import Column, ForeignKey, Integer, String
from sqlalchemy.orm import relationship

from app.core.database import Base


class CustomerProfile(Base):
    __tablename__ = "customer_profiles"

    user_id = Column(Integer, ForeignKey("users.user_id"), primary_key=True)
    avatar = Column(String(500), nullable=False, default="")
    birthday = Column(String(10), nullable=False, default="")
    address = Column(String(255), nullable=False, default="")

    user = relationship("User", back_populates="customer_profile")
