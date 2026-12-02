"""Router `customer` – APIs khách hàng.

Cung cấp các API cho phân hệ Khách hàng (/api/v1/customer):
- GET  /customer/profile                : Lấy hồ sơ tài khoản đang đăng nhập
- PUT  /customer/profile                : Cập nhật họ tên và số điện thoại
- GET  /customer/bookings               : Danh sách lịch sử đặt lịch của khách hàng
- GET  /customer/bookings/{booking_id}  : Chi tiết một lịch hẹn của khách hàng
- GET  /customer/invoices               : Danh sách hóa đơn của khách hàng
- GET  /customer/invoices/{invoice_id}  : Chi tiết một hóa đơn điện tử
- GET  /customer/reviews                : Danh sách đánh giá dịch vụ
- POST /customer/reviews                : Gửi đánh giá cho buổi cắt tóc
"""
from copy import deepcopy
from datetime import datetime
import re
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, Header, HTTPException, Query, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
import jwt
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.core.security import decode_token
from app.models.user import User
from app.utils.response import error, success

router = APIRouter(prefix="/customer", tags=["customer"])
bearer_scheme = HTTPBearer(auto_error=False)

VALID_APPOINTMENT_STATUSES = {"pending", "confirmed", "rejected", "completed", "cancelled"}
VALID_INVOICE_STATUSES = {"paid", "unpaid", "refunded"}
VALID_PAYMENT_METHODS = {"cash", "transfer", "card"}
DEFAULT_CUSTOMER_ID = 4


# ============================================================================
# SCHEMAS DỮ LIỆU CUSTOMER
# ============================================================================

class CustomerProfileUpdateRequest(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=100, description="Họ và tên khách hàng")
    phone: str = Field(..., min_length=8, max_length=20, description="Số điện thoại liên hệ")


class CustomerReviewCreateRequest(BaseModel):
    appointment_id: Optional[int] = Field(default=None, ge=1, description="ID lịch hẹn đã hoàn thành")
    barber_id: Optional[int] = Field(default=None, ge=1, description="ID thợ cắt tóc")
    barber_name: Optional[str] = Field(default=None, max_length=100, description="Tên thợ cắt tóc")
    service_id: Optional[int] = Field(default=None, ge=1, description="ID dịch vụ")
    service_name: Optional[str] = Field(default=None, max_length=150, description="Tên dịch vụ đã sử dụng")
    rating: int = Field(..., ge=1, le=5, description="Số sao đánh giá (1 - 5)")
    comment: str = Field(..., min_length=3, max_length=1000, description="Nội dung đánh giá")


# ============================================================================
# DỮ LIỆU MẪU PHÂN HỆ KHÁCH HÀNG (ĐỒNG BỘ VỚI ADMIN & FRONTEND)
# ============================================================================

CUSTOMERS_DB: List[Dict[str, Any]] = [
    {
        "id": 4,
        "code": "USR-004",
        "username": "giahuy",
        "full_name": "Hoàng Gia Huy",
        "email": "giahuy@gmail.com",
        "phone": "0987654321",
        "avatar": "https://images.unsplash.com/photo-1535713875002-d1d0cf377fde?w=240&auto=format&fit=crop&q=80",
        "birthday": "1995-08-15",
        "address": "24 Hàng Bạc, Hoàn Kiếm, Hà Nội",
        "role": "customer",
        "tier": "VIP",
        "status": "active",
        "created_at": "2026-10-02",
    },
    {
        "id": 5,
        "code": "USR-005",
        "username": "quangvinh",
        "full_name": "Đặng Quang Vinh",
        "email": "quangvinh@gmail.com",
        "phone": "0978123456",
        "avatar": "https://images.unsplash.com/photo-1570295999919-56ceb5ecca61?w=240&auto=format&fit=crop&q=80",
        "birthday": "1996-03-22",
        "address": "18 Tràng Tiền, Hoàn Kiếm, Hà Nội",
        "role": "customer",
        "tier": "Thân Thiết",
        "status": "active",
        "created_at": "2026-10-08",
    },
]

CUSTOMER_BOOKINGS_DB: List[Dict[str, Any]] = [
    {
        "id": 101,
        "booking_code": "BK-2026-101",
        "customer_id": 4,
        "barber_id": 1,
        "barber_name": "Nguyễn Hoàng Nam",
        "service_id": 2,
        "service_name": "Combo Đế Vương 7 Bước",
        "category": "Combo VIP",
        "chair": "Ghế Barber VIP 01",
        "branch": "Hàng Bạc, Hoàn Kiếm, Hà Nội",
        "appointment_date": "2026-11-14T10:00:00",
        "date": "2026-11-14",
        "time": "10:00",
        "total_price": 220000,
        "status": "completed",
        "notes": "Cắt Skin Fade gọn gàng hai bên",
    },
    {
        "id": 103,
        "booking_code": "BK-2026-103",
        "customer_id": 4,
        "barber_id": 2,
        "barber_name": "Lê Minh Tuấn",
        "service_id": 3,
        "service_name": "Uốn Xoăn Hàn Quốc / Fly / Texture",
        "category": "Uốn Tóc Nam",
        "chair": "Ghế 02",
        "branch": "Hàng Bạc, Hoàn Kiếm, Hà Nội",
        "appointment_date": "2026-11-28T10:00:00",
        "date": "2026-11-28",
        "time": "10:00",
        "total_price": 450000,
        "status": "confirmed",
        "notes": "Uốn phồng nhẹ tự nhiên",
    },
    {
        "id": 104,
        "booking_code": "BK-2026-104",
        "customer_id": 4,
        "barber_id": 4,
        "barber_name": "Trần Đức Anh",
        "service_id": 1,
        "service_name": "Cắt Tóc Nam Chuẩn Barber",
        "category": "Cắt Tạo Kiểu",
        "chair": "Ghế 04",
        "branch": "Hàng Bạc, Hoàn Kiếm, Hà Nội",
        "appointment_date": "2026-11-30T15:30:00",
        "date": "2026-11-30",
        "time": "15:30",
        "total_price": 150000,
        "status": "pending",
        "notes": "",
    },
    {
        "id": 105,
        "booking_code": "BK-2026-095",
        "customer_id": 4,
        "barber_id": 3,
        "barber_name": "Phạm Quốc Bảo",
        "service_id": 5,
        "service_name": "Cạo Râu & Mặt Khăn Nóng Classic",
        "category": "Cạo Râu Classic",
        "chair": "Ghế 03",
        "branch": "Hàng Bạc, Hoàn Kiếm, Hà Nội",
        "appointment_date": "2026-10-15T16:00:00",
        "date": "2026-10-15",
        "time": "16:00",
        "total_price": 100000,
        "status": "cancelled",
        "notes": "Khách bận công tác đột xuất",
    },
    {
        "id": 102,
        "booking_code": "BK-2026-102",
        "customer_id": 5,
        "barber_id": 2,
        "barber_name": "Lê Minh Tuấn",
        "service_id": 3,
        "service_name": "Uốn Định Hình Hàn Quốc + Cắt Thương Gia",
        "category": "Combo Uốn + Cắt",
        "chair": "Ghế 02",
        "branch": "Hàng Bạc, Hoàn Kiếm, Hà Nội",
        "appointment_date": "2026-11-14T11:30:00",
        "date": "2026-11-14",
        "time": "11:30",
        "total_price": 450000,
        "status": "completed",
        "notes": "",
    },
]

CUSTOMER_INVOICES_DB: List[Dict[str, Any]] = [
    {
        "id": 1,
        "invoice_code": "INV-2026-001",
        "appointment_id": 101,
        "appointment_code": "BK-2026-101",
        "customer_id": 4,
        "customer_name": "Hoàng Gia Huy",
        "barber_name": "Nguyễn Hoàng Nam",
        "chair": "Ghế Barber VIP 01",
        "service_name": "Combo Đế Vương 7 Bước",
        "created_at": "2026-11-14 10:25",
        "date": "2026-11-14",
        "time": "10:25",
        "payment_method": "transfer",
        "payment_status": "paid",
        "subtotal": 270000,
        "discount": 20000,
        "total_amount": 250000,
        "notes": "Thanh toán chuyển khoản VietQR",
        "items": [
            {"service_name": "Combo Đế Vương 7 Bước", "quantity": 1, "unit_price": 220000},
            {"service_name": "Sáp vuốt tóc Volcanic Clay", "quantity": 1, "unit_price": 50000},
        ],
    },
    {
        "id": 2,
        "invoice_code": "INV-2026-002",
        "appointment_id": 102,
        "appointment_code": "BK-2026-102",
        "customer_id": 5,
        "customer_name": "Đặng Quang Vinh",
        "barber_name": "Lê Minh Tuấn",
        "chair": "Ghế 02",
        "service_name": "Uốn Định Hình Hàn Quốc + Cắt Thương Gia",
        "created_at": "2026-11-14 12:10",
        "date": "2026-11-14",
        "time": "12:10",
        "payment_method": "card",
        "payment_status": "paid",
        "subtotal": 500000,
        "discount": 50000,
        "total_amount": 450000,
        "notes": "Giảm 50.000đ ưu đãi combo Uốn + Cắt",
        "items": [
            {"service_name": "Uốn Định Hình Hàn Quốc", "quantity": 1, "unit_price": 380000},
            {"service_name": "Cắt Tóc Thương Gia", "quantity": 1, "unit_price": 120000},
        ],
    },
    {
        "id": 3,
        "invoice_code": "INV-2026-005",
        "appointment_id": 103,
        "appointment_code": "BK-2026-103",
        "customer_id": 4,
        "customer_name": "Hoàng Gia Huy",
        "barber_name": "Lê Minh Tuấn",
        "chair": "Ghế 02",
        "service_name": "Uốn Xoăn Hàn Quốc / Fly / Texture",
        "created_at": "2026-11-28 10:00",
        "date": "2026-11-28",
        "time": "10:00",
        "payment_method": "cash",
        "payment_status": "unpaid",
        "subtotal": 450000,
        "discount": 45000,
        "total_amount": 405000,
        "notes": "Thanh toán tại quầy sau khi hoàn tất dịch vụ",
        "items": [
            {"service_name": "Uốn Xoăn Hàn Quốc / Fly / Texture", "quantity": 1, "unit_price": 450000},
        ],
    },
]

CUSTOMER_REVIEWS_DB: List[Dict[str, Any]] = [
    {
        "id": 1,
        "customer_id": 4,
        "customer_name": "Hoàng Gia Huy",
        "customer_tier": "VIP",
        "appointment_id": 101,
        "barber_id": 1,
        "barber_name": "Nguyễn Hoàng Nam",
        "service_id": 2,
        "service_name": "Combo Đế Vương 7 Bước",
        "rating": 5,
        "comment": "Thợ cắt cực kỳ tỉ mỉ, Skin Fade sắc nét và khăn nóng tinh dầu thảo mộc rất thư giãn.",
        "verified": True,
        "created_at": "2026-11-14 11:00",
    },
    {
        "id": 2,
        "customer_id": 5,
        "customer_name": "Đặng Quang Vinh",
        "customer_tier": "Thân Thiết",
        "appointment_id": 102,
        "barber_id": 2,
        "barber_name": "Lê Minh Tuấn",
        "service_id": 3,
        "service_name": "Uốn Định Hình Hàn Quốc + Cắt Thương Gia",
        "rating": 5,
        "comment": "Lần đầu uốn tóc nhưng được tư vấn phom rất hợp khuôn mặt, tóc bồng bềnh tự nhiên.",
        "verified": True,
        "created_at": "2026-11-14 13:30",
    },
]


# ============================================================================
# HÀM HỖ TRỢ & PHÂN QUYỀN CUSTOMER
# ============================================================================

def _find_customer(customer_id: int) -> Optional[Dict[str, Any]]:
    return next((c for c in CUSTOMERS_DB if c["id"] == customer_id), None)


def _paginate(items: List[Dict[str, Any]], page: int, limit: int) -> Dict[str, Any]:
    total = len(items)
    start = (page - 1) * limit
    return {
        "items": items[start : start + limit],
        "total": total,
        "page": page,
        "limit": limit,
    }


def _validate_phone(phone: str) -> str:
    cleaned = phone.strip()
    digits_only = re.sub(r"[\s.\-()]", "", cleaned)
    if digits_only.startswith("+"):
        digits_only = digits_only[1:]
    if not digits_only.isdigit() or not (9 <= len(digits_only) <= 15):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=error("VALIDATION_ERROR", "Số điện thoại không hợp lệ (cần từ 9 đến 15 chữ số)."),
        )
    return cleaned


def require_customer(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
    x_role: Optional[str] = Header(default=None, alias="X-Role", description="Vai trò người gọi: customer"),
    x_customer_id: Optional[int] = Header(
        default=None,
        alias="X-Customer-Id",
        description="ID khách hàng mẫu khi thử nghiệm Swagger (mặc định: 4)",
    ),
) -> Dict[str, Any]:
    """Kiểm tra quyền Customer qua `Authorization: Bearer <token>` hoặc Header `X-Role`."""
    if x_role is not None and x_role.strip().lower() != "customer":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=error("FORBIDDEN", "Bạn không có quyền truy cập chức năng khách hàng (yêu cầu quyền customer)."),
        )

    customer_id = x_customer_id if x_customer_id is not None else DEFAULT_CUSTOMER_ID

    if credentials and credentials.credentials:
        token = credentials.credentials.strip()
        if token in ("admin-token", "demo-admin-token", "barber-token", "demo-barber-token"):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=error("FORBIDDEN", "Token hiện tại không phải tài khoản khách hàng (customer)."),
            )
        if token not in ("customer-token", "demo-customer-token"):
            try:
                payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
            except jwt.PyJWTError:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail=error("UNAUTHORIZED", "Token không hợp lệ hoặc đã hết hạn."),
                )
            role = str(payload.get("role", "")).strip().lower()
            if role and role != "customer":
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail=error("FORBIDDEN", "Chỉ tài khoản Customer mới có quyền thực hiện thao tác này."),
                )
            raw_sub = payload.get("sub") or payload.get("user_id") or payload.get("id")
            if raw_sub is not None:
                try:
                    customer_id = int(raw_sub)
                except (TypeError, ValueError):
                    raise HTTPException(
                        status_code=status.HTTP_401_UNAUTHORIZED,
                        detail=error("UNAUTHORIZED", "Token chứa định danh người dùng không hợp lệ."),
                    )

    customer = _find_customer(customer_id)
    if not customer:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=error("NOT_FOUND", f"Không tìm thấy hồ sơ khách hàng có ID={customer_id}."),
        )
    if customer.get("status") == "locked":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=error("FORBIDDEN", "Tài khoản khách hàng hiện đang bị tạm khóa."),
        )
    return customer


def require_authenticated_customer(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    if not credentials or not credentials.credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=error("UNAUTHORIZED", "Vui lòng đăng nhập để xem hồ sơ."),
        )

    try:
        payload = decode_token(credentials.credentials.strip())
    except jwt.PyJWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=error("INVALID_TOKEN", "Token đăng nhập không hợp lệ hoặc đã hết hạn."),
        )

    if str(payload.get("role", "")).lower() != "customer":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=error("FORBIDDEN", "Chỉ tài khoản khách hàng mới có thể truy cập hồ sơ này."),
        )

    raw_user_id = payload.get("id") or payload.get("sub")
    try:
        user_id = int(raw_user_id)
    except (TypeError, ValueError):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=error("INVALID_TOKEN", "Token không chứa định danh tài khoản hợp lệ."),
        )

    user = db.query(User).filter(User.user_id == user_id).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=error("USER_NOT_FOUND", "Không tìm thấy tài khoản khách hàng."),
        )
    if not user.role or (user.role.role_name or "").lower() != "customer":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=error("FORBIDDEN", "Tài khoản hiện tại không có quyền khách hàng."),
        )
    if (user.status or "active").lower() == "locked":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=error("ACCOUNT_LOCKED", "Tài khoản của bạn đang bị tạm khóa."),
        )
    return user


def _format_registered_profile(user: User) -> Dict[str, Any]:
    return {
        "id": user.user_id,
        "code": f"USR-{user.user_id:03d}",
        "username": user.username,
        "full_name": user.full_name or user.username,
        "email": user.email or "",
        "phone": user.phone or "",
        "role": user.role.role_name.lower() if user.role and user.role.role_name else "customer",
        "status": user.status or "active",
        "created_at": user.created_at.isoformat() if user.created_at else None,
    }


# ============================================================================
# CÁC ENDPOINT MODULE KHÁCH HÀNG (/api/v1/customer)
# ============================================================================

@router.get("/profile")
def get_customer_profile(current_customer: User = Depends(require_authenticated_customer)):
    """Lấy thông tin hồ sơ của khách hàng đang đăng nhập."""
    return success(
        data=_format_registered_profile(current_customer),
        message="Lấy thông tin hồ sơ khách hàng thành công",
    )


@router.put("/profile")
def update_customer_profile(
    payload: CustomerProfileUpdateRequest,
    current_customer: User = Depends(require_authenticated_customer),
    db: Session = Depends(get_db),
):
    """Cập nhật họ tên và số điện thoại của tài khoản khách hàng trong database."""
    cleaned_name = payload.full_name.strip()
    if len(cleaned_name) < 2:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=error("VALIDATION_ERROR", "Họ và tên phải có ít nhất 2 ký tự."),
        )

    cleaned_phone = _validate_phone(payload.phone)
    duplicate_phone = (
        db.query(User)
        .filter(User.phone == cleaned_phone, User.user_id != current_customer.user_id)
        .first()
    )
    if duplicate_phone:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=error("PHONE_ALREADY_EXISTS", "Số điện thoại này đã được tài khoản khác sử dụng."),
        )

    current_customer.full_name = cleaned_name
    current_customer.phone = cleaned_phone
    db.commit()
    db.refresh(current_customer)

    return success(
        data=_format_registered_profile(current_customer),
        message="Cập nhật hồ sơ khách hàng thành công",
    )


@router.get("/bookings")
def list_customer_bookings(
    status_filter: Optional[str] = Query(
        default=None,
        alias="status",
        description="Lọc trạng thái: all | upcoming | pending | confirmed | rejected | completed | cancelled",
    ),
    search: Optional[str] = Query(default=None, description="Tìm theo mã đặt lịch, tên dịch vụ hoặc tên Barber"),
    page: int = Query(default=1, ge=1, description="Trang hiện tại"),
    limit: int = Query(default=10, ge=1, le=100, description="Số bản ghi mỗi trang"),
    current_customer: Dict[str, Any] = Depends(require_customer),
):
    """Lấy danh sách lịch sử đặt lịch của khách hàng hiện tại."""
    my_bookings = [
        deepcopy(b)
        for b in CUSTOMER_BOOKINGS_DB
        if b["customer_id"] == current_customer["id"]
    ]
    my_bookings.sort(key=lambda b: b["appointment_date"], reverse=True)

    summary = {
        "total_bookings": len(my_bookings),
        "upcoming": len([b for b in my_bookings if b["status"] in ("pending", "confirmed")]),
        "completed": len([b for b in my_bookings if b["status"] == "completed"]),
        "cancelled": len([b for b in my_bookings if b["status"] == "cancelled"]),
        "rejected": len([b for b in my_bookings if b["status"] == "rejected"]),
    }

    items = my_bookings
    if status_filter and status_filter.strip().lower() != "all":
        st = status_filter.strip().lower()
        if st == "upcoming":
            items = [b for b in items if b["status"] in ("pending", "confirmed")]
        elif st in VALID_APPOINTMENT_STATUSES:
            items = [b for b in items if b["status"] == st]
        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=error(
                    "VALIDATION_ERROR",
                    "Trạng thái lọc không hợp lệ (hỗ trợ: all, upcoming, pending, confirmed, rejected, completed, cancelled).",
                ),
            )

    if search:
        kw = search.strip().lower()
        items = [
            b for b in items
            if kw in b["booking_code"].lower()
            or kw in b["service_name"].lower()
            or kw in b["barber_name"].lower()
        ]

    for item in items:
        item["can_cancel"] = item["status"] in ("pending", "confirmed")

    paginated = _paginate(items, page, limit)
    paginated["summary"] = summary
    return success(data=paginated, message="Lấy danh sách lịch hẹn thành công")


@router.get("/bookings/{booking_id}")
def get_customer_booking_detail(
    booking_id: int,
    current_customer: Dict[str, Any] = Depends(require_customer),
):
    """Lấy chi tiết một lịch hẹn của khách hàng hiện tại."""
    booking = next((b for b in CUSTOMER_BOOKINGS_DB if b["id"] == booking_id), None)
    if not booking:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=error("NOT_FOUND", f"Không tìm thấy lịch hẹn có ID={booking_id}."),
        )
    if booking["customer_id"] != current_customer["id"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=error("FORBIDDEN", "Bạn không có quyền xem lịch hẹn của khách hàng khác."),
        )
    data = deepcopy(booking)
    data["can_cancel"] = data["status"] in ("pending", "confirmed")
    return success(data=data, message="Lấy chi tiết lịch hẹn thành công")


@router.get("/invoices")
def list_customer_invoices(
    payment_status: Optional[str] = Query(
        default=None,
        alias="status",
        description="Lọc trạng thái thanh toán: all | paid | unpaid | refunded",
    ),
    payment_method: Optional[str] = Query(
        default=None,
        description="Lọc phương thức thanh toán: all | cash | transfer | card",
    ),
    search: Optional[str] = Query(default=None, description="Tìm theo mã HĐ, mã đặt lịch, dịch vụ hoặc Barber"),
    page: int = Query(default=1, ge=1, description="Trang hiện tại"),
    limit: int = Query(default=10, ge=1, le=100, description="Số bản ghi mỗi trang"),
    current_customer: Dict[str, Any] = Depends(require_customer),
):
    """Lấy danh sách hóa đơn của khách hàng hiện tại."""
    my_invoices = [
        deepcopy(inv)
        for inv in CUSTOMER_INVOICES_DB
        if inv["customer_id"] == current_customer["id"]
    ]
    my_invoices.sort(key=lambda inv: inv["created_at"], reverse=True)

    summary = {
        "total_invoices": len(my_invoices),
        "total_spent": sum(inv["total_amount"] for inv in my_invoices if inv["payment_status"] == "paid"),
        "total_discount": sum(inv["discount"] for inv in my_invoices if inv["payment_status"] == "paid"),
        "unpaid_amount": sum(inv["total_amount"] for inv in my_invoices if inv["payment_status"] == "unpaid"),
        "refunded_amount": sum(inv["total_amount"] for inv in my_invoices if inv["payment_status"] == "refunded"),
    }

    items = my_invoices
    if payment_status and payment_status.strip().lower() != "all":
        st = payment_status.strip().lower()
        if st not in VALID_INVOICE_STATUSES:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=error("VALIDATION_ERROR", "Trạng thái hóa đơn chỉ nhận: all, paid, unpaid, refunded."),
            )
        items = [inv for inv in items if inv["payment_status"] == st]

    if payment_method and payment_method.strip().lower() != "all":
        pm = payment_method.strip().lower()
        if pm not in VALID_PAYMENT_METHODS:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=error("VALIDATION_ERROR", "Phương thức thanh toán chỉ nhận: all, cash, transfer, card."),
            )
        items = [inv for inv in items if inv["payment_method"] == pm]

    if search:
        kw = search.strip().lower()
        items = [
            inv for inv in items
            if kw in inv["invoice_code"].lower()
            or kw in inv["appointment_code"].lower()
            or kw in inv["service_name"].lower()
            or kw in inv["barber_name"].lower()
        ]

    paginated = _paginate(items, page, limit)
    paginated["summary"] = summary
    return success(data=paginated, message="Lấy danh sách hóa đơn thành công")


@router.get("/invoices/{invoice_id}")
def get_customer_invoice_detail(
    invoice_id: int,
    current_customer: Dict[str, Any] = Depends(require_customer),
):
    """Lấy chi tiết một hóa đơn điện tử của khách hàng hiện tại."""
    invoice = next((inv for inv in CUSTOMER_INVOICES_DB if inv["id"] == invoice_id), None)
    if not invoice:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=error("NOT_FOUND", f"Không tìm thấy hóa đơn có ID={invoice_id}."),
        )
    if invoice["customer_id"] != current_customer["id"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=error("FORBIDDEN", "Bạn không có quyền xem hóa đơn của khách hàng khác."),
        )
    return success(data=deepcopy(invoice), message="Lấy chi tiết hóa đơn thành công")


@router.get("/reviews")
def list_customer_reviews(
    rating: Optional[int] = Query(default=None, ge=1, le=5, description="Lọc theo số sao (1-5)"),
    mine_only: bool = Query(default=False, description="Chỉ lấy đánh giá do tài khoản hiện tại gửi"),
    page: int = Query(default=1, ge=1, description="Trang hiện tại"),
    limit: int = Query(default=10, ge=1, le=100, description="Số bản ghi mỗi trang"),
    current_customer: Dict[str, Any] = Depends(require_customer),
):
    """Lấy danh sách đánh giá dịch vụ và thống kê điểm trung bình."""
    items = deepcopy(CUSTOMER_REVIEWS_DB)
    items.sort(key=lambda r: r["id"], reverse=True)

    if mine_only:
        items = [r for r in items if r["customer_id"] == current_customer["id"]]

    total_reviews = len(items)
    avg_rating = round(sum(r["rating"] for r in items) / total_reviews, 2) if total_reviews else 0.0
    breakdown = {str(star): len([r for r in items if r["rating"] == star]) for star in range(5, 0, -1)}

    if rating is not None:
        items = [r for r in items if r["rating"] == rating]

    paginated = _paginate(items, page, limit)
    paginated["summary"] = {
        "average_rating": avg_rating,
        "total_reviews": total_reviews,
        "breakdown": breakdown,
    }
    return success(data=paginated, message="Lấy danh sách đánh giá thành công")


@router.post("/reviews", status_code=status.HTTP_201_CREATED)
def create_customer_review(
    payload: CustomerReviewCreateRequest,
    current_customer: Dict[str, Any] = Depends(require_customer),
):
    """Gửi đánh giá mới cho buổi cắt tóc đã hoàn thành."""
    cleaned_comment = payload.comment.strip()
    if len(cleaned_comment) < 3:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=error("VALIDATION_ERROR", "Nội dung đánh giá phải có ít nhất 3 ký tự."),
        )

    barber_id = payload.barber_id
    barber_name = payload.barber_name.strip() if payload.barber_name else None
    service_id = payload.service_id
    service_name = payload.service_name.strip() if payload.service_name else None
    verified = False

    if payload.appointment_id is not None:
        booking = next((b for b in CUSTOMER_BOOKINGS_DB if b["id"] == payload.appointment_id), None)
        if not booking:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=error("NOT_FOUND", f"Không tìm thấy lịch hẹn có ID={payload.appointment_id}."),
            )
        if booking["customer_id"] != current_customer["id"]:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=error("FORBIDDEN", "Bạn chỉ có thể đánh giá lịch hẹn của chính mình."),
            )
        if booking["status"] != "completed":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=error("APPOINTMENT_NOT_COMPLETED", "Chỉ có thể gửi đánh giá cho lịch hẹn đã hoàn thành."),
            )
        duplicate = next((r for r in CUSTOMER_REVIEWS_DB if r.get("appointment_id") == payload.appointment_id), None)
        if duplicate:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=error("REVIEW_ALREADY_EXISTS", "Lịch hẹn này đã được đánh giá trước đó."),
            )

        barber_id = barber_id or booking["barber_id"]
        barber_name = barber_name or booking["barber_name"]
        service_id = service_id or booking["service_id"]
        service_name = service_name or booking["service_name"]
        verified = True
    elif not barber_id and not barber_name:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=error("VALIDATION_ERROR", "Vui lòng cung cấp appointment_id hoặc thông tin thợ cắt tóc."),
        )

    next_id = max((r["id"] for r in CUSTOMER_REVIEWS_DB), default=0) + 1
    new_review = {
        "id": next_id,
        "customer_id": current_customer["id"],
        "customer_name": current_customer["full_name"],
        "customer_tier": current_customer.get("tier", "Mới"),
        "appointment_id": payload.appointment_id,
        "barber_id": barber_id,
        "barber_name": barber_name or f"Barber #{barber_id}",
        "service_id": service_id,
        "service_name": service_name or "Dịch vụ tại BarberHub",
        "rating": payload.rating,
        "comment": cleaned_comment,
        "verified": verified,
        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
    }
    CUSTOMER_REVIEWS_DB.append(new_review)
    return success(data=deepcopy(new_review), message="Gửi đánh giá thành công")
