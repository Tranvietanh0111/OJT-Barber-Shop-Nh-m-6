"""Router `auth` – Xác thực Đăng ký, Đăng nhập, Kiểm tra email, Quên mật khẩu (lưu MySQL bảng `users`)."""
from datetime import datetime
from typing import Any, Dict

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user
from app.core.security import create_access_token, hash_password, verify_password
from app.core.seed import ensure_roles
from app.models.user import User
from app.utils.response import error, success

router = APIRouter(prefix="/auth", tags=["Authentication (Xác thực)"])


class LoginRequest(BaseModel):
    email: str = Field(..., min_length=3, description="Email đăng nhập")
    password: str = Field(..., min_length=6, description="Mật khẩu")


class RegisterRequest(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=100, description="Họ và tên")
    email: str = Field(..., min_length=5, description="Địa chỉ email")
    phone: str = Field(..., min_length=8, max_length=20, description="Số điện thoại")
    password: str = Field(..., min_length=6, description="Mật khẩu")


class ForgotPasswordRequest(BaseModel):
    email: str = Field(..., min_length=5, description="Email đã đăng ký")


class ChangePasswordRequest(BaseModel):
    old_password: str = Field(..., min_length=1, description="Mật khẩu hiện tại")
    new_password: str = Field(..., min_length=6, description="Mật khẩu mới")


def _unique_username(db: Session, email: str) -> str:
    base = (email.split("@")[0] if "@" in email else email).strip().lower() or "user"
    base = "".join(ch for ch in base if ch.isalnum() or ch in ("_", "."))[:60] or "user"
    candidate = base
    suffix = 1
    while db.query(User).filter(User.username == candidate).first() is not None:
        candidate = f"{base}_{suffix}"
        suffix += 1
    return candidate


@router.post("/login")
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    """Đăng nhập từ bảng `users` trên MySQL và trả về JWT access_token + thông tin user."""
    clean_email = payload.email.strip().lower()
    user = db.query(User).filter(func.lower(User.email) == clean_email).first()
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=error("INVALID_CREDENTIALS", "Email hoặc mật khẩu không đúng."),
        )
    if (user.status or "active").lower() == "locked":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=error("ACCOUNT_LOCKED", "Tài khoản của bạn đang bị tạm khóa."),
        )

    role_name = user.role.role_name.lower() if user.role and user.role.role_name else "customer"
    token = create_access_token(
        {
            "sub": str(user.user_id),
            "id": user.user_id,
            "email": user.email,
            "full_name": user.full_name or user.username,
            "role": role_name,
        }
    )
    return success(
        data={
            "access_token": token,
            "token_type": "bearer",
            "user": {
                "id": user.user_id,
                "email": user.email,
                "full_name": user.full_name or user.username,
                "phone": user.phone or "",
                "role": role_name,
            },
        },
        message="Đăng nhập thành công",
    )


@router.post("/register", status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest, db: Session = Depends(get_db)):
    """Đăng ký tài khoản khách hàng mới và lưu vĩnh viễn vào bảng `users` trong MySQL."""
    clean_email = payload.email.strip().lower()
    if db.query(User).filter(func.lower(User.email) == clean_email).first():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=error("EMAIL_ALREADY_EXISTS", "Email này đã được đăng ký."),
        )

    roles = ensure_roles(db)
    new_user = User(
        username=_unique_username(db, clean_email),
        password_hash=hash_password(payload.password),
        full_name=payload.full_name.strip(),
        email=clean_email,
        phone=payload.phone.strip(),
        role_id=roles["customer"].role_id,
        status="active",
        created_at=datetime.now(),
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    return success(
        data={"id": new_user.user_id, "email": new_user.email, "full_name": new_user.full_name},
        message="Đăng ký tài khoản thành công",
    )


@router.get("/check-email")
def check_email(
    email: str = Query(..., min_length=3, description="Email cần kiểm tra"),
    db: Session = Depends(get_db),
):
    """Kiểm tra email còn khả dụng trong bảng `users` hay chưa."""
    clean_email = email.strip().lower()
    available = db.query(User).filter(func.lower(User.email) == clean_email).first() is None
    return success(
        data={"email": clean_email, "available": available},
        message="Email có thể sử dụng" if available else "Email này đã được đăng ký",
    )


@router.post("/forgot-password")
def forgot_password(payload: ForgotPasswordRequest, db: Session = Depends(get_db)):
    """Gửi yêu cầu đặt lại mật khẩu cho email đã đăng ký."""
    clean_email = payload.email.strip().lower()
    user = db.query(User).filter(func.lower(User.email) == clean_email).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=error("EMAIL_NOT_FOUND", "Email này chưa được đăng ký trong hệ thống."),
        )
    return success(
        data={"email": user.email},
        message="Đã gửi liên kết đặt lại mật khẩu tới email của bạn.",
    )


@router.get("/me")
def get_me(current_user: Dict[str, Any] = Depends(get_current_user)):
    """Lấy thông tin tài khoản đang đăng nhập."""
    return success(data=current_user, message="Lấy thông tin tài khoản thành công")


@router.put("/change-password")
def change_password(
    payload: ChangePasswordRequest,
    db: Session = Depends(get_db),
    current_user: Dict[str, Any] = Depends(get_current_user),
):
    """Đổi mật khẩu bằng tài khoản đang đăng nhập."""
    try:
        user_id = int(current_user.get("id"))
    except (TypeError, ValueError):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=error("UNAUTHORIZED", "Không xác định được tài khoản đăng nhập."),
        )

    user = db.query(User).filter(User.user_id == user_id).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=error("USER_NOT_FOUND", "Không tìm thấy tài khoản."),
        )
    if not verify_password(payload.old_password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=error("INVALID_OLD_PASSWORD", "Mật khẩu hiện tại không đúng."),
        )
    if verify_password(payload.new_password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=error("PASSWORD_REUSED", "Mật khẩu mới không được trùng mật khẩu hiện tại."),
        )

    user.password_hash = hash_password(payload.new_password)
    db.commit()
    return success(data=None, message="Đổi mật khẩu thành công.")
