"""Router `auth` – Xác thực Đăng ký, Đăng nhập, Kiểm tra email, Quên mật khẩu (/api/v1/auth)."""
from datetime import datetime
from typing import Any, Dict, List

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field

from app.core.deps import get_current_user
from app.core.security import create_access_token, hash_password, verify_password
from app.routers import admin_users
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


# Kho tài khoản xác thực (đồng bộ sẵn 3 tài khoản demo của hệ thống)
AUTH_ACCOUNTS: List[Dict[str, Any]] = [
    {
        "id": 1,
        "full_name": "Trần Văn Thắng",
        "email": "admin@example.com",
        "phone": "0901234567",
        "role": "admin",
        "status": "active",
        "password_hash": hash_password("123456"),
    },
    {
        "id": 2,
        "full_name": "Nguyễn Hoàng Nam",
        "email": "barber@example.com",
        "phone": "0912345678",
        "role": "barber",
        "status": "active",
        "password_hash": hash_password("123456"),
    },
    {
        "id": 4,
        "full_name": "Hoàng Gia Huy",
        "email": "customer@example.com",
        "phone": "0987654321",
        "role": "customer",
        "status": "active",
        "password_hash": hash_password("123456"),
    },
]


def _find_by_email(email: str):
    target = email.strip().lower()
    for acc in AUTH_ACCOUNTS:
        if acc["email"].lower() == target:
            return acc
    return None


@router.post("/login")
def login(payload: LoginRequest):
    """Đăng nhập và trả về JWT access_token + thông tin user."""
    acc = _find_by_email(payload.email)
    if not acc or not verify_password(payload.password, acc["password_hash"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=error("INVALID_CREDENTIALS", "Email hoặc mật khẩu không đúng."),
        )
    if acc.get("status") == "locked":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=error("ACCOUNT_LOCKED", "Tài khoản của bạn đang bị tạm khóa."),
        )

    token = create_access_token(
        {
            "sub": str(acc["id"]),
            "id": acc["id"],
            "email": acc["email"],
            "full_name": acc["full_name"],
            "role": acc["role"],
        }
    )
    return success(
        data={
            "access_token": token,
            "token_type": "bearer",
            "user": {
                "id": acc["id"],
                "email": acc["email"],
                "full_name": acc["full_name"],
                "phone": acc["phone"],
                "role": acc["role"],
            },
        },
        message="Đăng nhập thành công",
    )


@router.post("/register", status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest):
    """Đăng ký tài khoản khách hàng mới và đồng bộ vào danh sách quản lý người dùng."""
    email = payload.email.strip().lower()
    if _find_by_email(email):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=error("EMAIL_ALREADY_EXISTS", "Email này đã được đăng ký."),
        )

    next_id = max((a["id"] for a in AUTH_ACCOUNTS), default=0) + 1
    new_acc = {
        "id": next_id,
        "full_name": payload.full_name.strip(),
        "email": email,
        "phone": payload.phone.strip(),
        "role": "customer",
        "status": "active",
        "password_hash": hash_password(payload.password),
    }
    AUTH_ACCOUNTS.append(new_acc)

    # Đồng bộ sang USERS_DB của Admin nếu chưa tồn tại
    if not any(u["email"].lower() == email for u in admin_users.USERS_DB):
        usr_id = max((u["id"] for u in admin_users.USERS_DB), default=0) + 1
        admin_users.USERS_DB.append(
            {
                "id": usr_id,
                "code": f"USR-{usr_id:03d}",
                "full_name": new_acc["full_name"],
                "email": new_acc["email"],
                "phone": new_acc["phone"],
                "role": "customer",
                "status": "active",
                "created_at": datetime.now().strftime("%Y-%m-%d"),
            }
        )

    return success(
        data={"id": new_acc["id"], "email": new_acc["email"], "full_name": new_acc["full_name"]},
        message="Đăng ký tài khoản thành công",
    )


@router.get("/check-email")
def check_email(email: str = Query(..., min_length=3, description="Email cần kiểm tra")):
    """Kiểm tra email còn khả dụng để đăng ký hay chưa."""
    available = _find_by_email(email) is None
    return success(
        data={"email": email.strip().lower(), "available": available},
        message="Email có thể sử dụng" if available else "Email này đã được đăng ký",
    )


@router.post("/forgot-password")
def forgot_password(payload: ForgotPasswordRequest):
    """Gửi yêu cầu đặt lại mật khẩu."""
    acc = _find_by_email(payload.email)
    if not acc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=error("EMAIL_NOT_FOUND", "Email này chưa được đăng ký trong hệ thống."),
        )
    return success(
        data={"email": acc["email"]},
        message="Đã gửi liên kết đặt lại mật khẩu tới email của bạn.",
    )


@router.get("/me")
def get_me(current_user: Dict[str, Any] = Depends(get_current_user)):
    """Lấy thông tin tài khoản đang đăng nhập."""
    return success(data=current_user, message="Lấy thông tin tài khoản thành công")
