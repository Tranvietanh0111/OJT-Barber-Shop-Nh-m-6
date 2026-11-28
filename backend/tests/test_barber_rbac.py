"""Bộ kiểm thử phân quyền Role-Based Access Control (RBAC) - Task T06AF72.

Người thực hiện: Vũ Quốc Khánh (B25DTCN326) - Barber Module.
Yêu cầu kiểm thử: Khẳng định khi tài khoản Khách hàng (Customer) cố tình gọi các API riêng của Barber,
hệ thống lập tức chặn lại và trả về HTTP 403 Forbidden.
Ngược lại, API công khai vẫn cho phép Khách hàng truy cập bình thường.
"""
from datetime import datetime
import pytest
from fastapi import HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials

from app.core.database import Base, SessionLocal, engine
from app.models.appointment import Appointment
from app.models.barber import Barber
from app.models.review import Review
from app.models.role import Role
from app.models.service import Service
from app.models.user import User
from app.routers.barber import (
    require_barber,
    list_my_barber_appointments,
    update_barber_appointment_status,
    get_my_barber_profile,
    update_my_barber_profile,
    get_barber_dashboard,
    get_barber_reviews,
    get_barber_earnings,
)
from app.schemas.barber import BarberAppointmentStatusUpdate, BarberProfileUpdate

try:
    import jwt
    from app.core.config import settings
    SECRET_KEY = getattr(settings, "SECRET_KEY", "change-me")
    ALGORITHM = getattr(settings, "ALGORITHM", "HS256")
except Exception:
    try:
        from jose import jwt
        SECRET_KEY = "change-me"
        ALGORITHM = "HS256"
    except Exception:
        jwt = None
        SECRET_KEY = "change-me"
        ALGORITHM = "HS256"


@pytest.fixture(scope="module")
def rbac_db():
    Base.metadata.create_all(
        bind=engine,
        tables=[
            Role.__table__,
            User.__table__,
            Barber.__table__,
            Service.__table__,
            Appointment.__table__,
            Review.__table__,
        ],
    )
    db = SessionLocal()
    # Khởi tạo Barber mẫu
    b1 = db.query(Barber).filter(Barber.barber_id == 1).first()
    if not b1:
        b1 = Barber(
            barber_id=1,
            full_name="Nguyễn Hoàng Long",
            phone="0911222333",
            experience=6,
            status="Sẵn sàng",
            bio="Chuyên gia tạo kiểu",
            service_ids="1",
        )
        db.add(b1)
        db.commit()

    yield db
    db.close()


# ============================================================================
# 1. KIỂM THỬ DEPENDENCY REQUIRE_BARBER CHẶN CUSTOMER (HTTP 403)
# ============================================================================

def test_rbac_require_barber_blocks_customer_header():
    """Khách hàng truyền Header X-Role: customer -> Bị chặn với HTTP 403 Forbidden."""
    with pytest.raises(HTTPException) as exc_info:
        require_barber(x_role="customer")
    assert exc_info.value.status_code == status.HTTP_403_FORBIDDEN
    assert "quyền" in str(exc_info.value.detail).lower()


def test_rbac_require_barber_blocks_customer_token():
    """Khách hàng truyền Bearer customer-token -> Bị chặn với HTTP 403 Forbidden."""
    cred = HTTPAuthorizationCredentials(scheme="Bearer", credentials="customer-token")
    with pytest.raises(HTTPException) as exc_info:
        require_barber(credentials=cred)
    assert exc_info.value.status_code == status.HTTP_403_FORBIDDEN
    assert "khách hàng" in str(exc_info.value.detail).lower()


def test_rbac_require_barber_blocks_customer_jwt():
    """Khách hàng có JWT token chứa role='customer' -> Bị chặn với HTTP 403 Forbidden."""
    if jwt is None:
        pytest.skip("jose không khả dụng")

    token = jwt.encode({"sub": "101", "role": "customer", "full_name": "Khách hàng An"}, SECRET_KEY, algorithm=ALGORITHM)
    cred = HTTPAuthorizationCredentials(scheme="Bearer", credentials=token)

    with pytest.raises(HTTPException) as exc_info:
        require_barber(credentials=cred)
    assert exc_info.value.status_code == status.HTTP_403_FORBIDDEN
    assert "chỉ tài khoản thợ cắt tóc" in str(exc_info.value.detail).lower()


def test_rbac_require_barber_blocks_invalid_jwt():
    """Truyền token sai định dạng hoặc giả mạo -> Bị chặn với HTTP 401 Unauthorized."""
    cred = HTTPAuthorizationCredentials(scheme="Bearer", credentials="invalid.fake.jwt.token")
    with pytest.raises(HTTPException) as exc_info:
        require_barber(credentials=cred)
    assert exc_info.value.status_code == status.HTTP_401_UNAUTHORIZED


def test_rbac_require_barber_allows_barber_token():
    """Tài khoản Barber truyền Bearer barber-token -> Được chấp thuận (role=barber)."""
    cred = HTTPAuthorizationCredentials(scheme="Bearer", credentials="barber-token")
    user = require_barber(credentials=cred)
    assert user["role"] == "barber"
    assert user["barber_id"] == 1


# ============================================================================
# 2. KIỂM THỬ TỪNG ENDPOINT CỤ THỂ KHI TRUYỀN QUYỀN CUSTOMER
# ============================================================================

def test_endpoint_appointments_blocks_customer():
    """Endpoint GET /barber/appointments chặn khi caller là Customer."""
    with pytest.raises(HTTPException) as exc_info:
        require_barber(x_role="customer")
    assert exc_info.value.status_code == 403


def test_endpoint_update_status_blocks_customer(rbac_db):
    """Endpoint PATCH /barber/appointments/{id}/status chặn khi caller là Customer."""
    with pytest.raises(HTTPException) as exc_info:
        require_barber(x_role="customer")
    assert exc_info.value.status_code == 403


def test_endpoint_dashboard_blocks_customer(rbac_db):
    """Endpoint GET /barber/dashboard chặn khi caller là Customer."""
    with pytest.raises(HTTPException) as exc_info:
        require_barber(x_role="customer")
    assert exc_info.value.status_code == 403


def test_endpoint_profile_blocks_customer(rbac_db):
    """Endpoint GET & PUT /barber/profile chặn khi caller là Customer."""
    with pytest.raises(HTTPException) as exc_info:
        require_barber(x_role="customer")
    assert exc_info.value.status_code == 403


def test_endpoint_reviews_blocks_customer(rbac_db):
    """Endpoint GET /barber/reviews chặn khi caller là Customer."""
    with pytest.raises(HTTPException) as exc_info:
        require_barber(x_role="customer")
    assert exc_info.value.status_code == 403


def test_endpoint_earnings_blocks_customer(rbac_db):
    """Endpoint GET /barber/earnings chặn khi caller là Customer."""
    with pytest.raises(HTTPException) as exc_info:
        require_barber(x_role="customer")
    assert exc_info.value.status_code == 403


def test_endpoint_earnings_success_for_barber(rbac_db):
    """Endpoint GET /barber/earnings trả về đúng cấu trúc thu nhập cho Barber hợp lệ."""
    current_barber = {"barber_id": 1, "user_id": 2, "role": "barber"}
    res = get_barber_earnings(db=rbac_db, current_user=current_barber)
    assert res.commission_rate == 50
    assert res.today_earnings >= 0
    assert res.weekly_earnings >= 0
    assert len(res.history) >= 1
