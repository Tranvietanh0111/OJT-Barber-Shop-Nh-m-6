"""Kiểm thử API Admin trên cơ sở dữ liệu SQLAlchemy."""
from datetime import date, time

import pytest
from fastapi.testclient import TestClient

from app.core.database import Base, SessionLocal, engine
from app.core.seed import seed_initial_data
from app.main import app
from app.models.appointment import Appointment
from app.models.barber import Barber
from app.models.customer_profile import CustomerProfile
from app.models.invoice import Invoice
from app.models.review import Review
from app.models.role import Role
from app.models.schedule import Schedule
from app.models.service import Service
from app.models.user import User

client = TestClient(app)

ADMIN_HEADERS = {"X-Role": "admin", "Authorization": "Bearer admin-token"}


@pytest.fixture(autouse=True)
def reset_admin_db():
    """Khôi phục sạch dữ liệu mẫu trên DB trước mỗi test case để test độc lập 100%."""
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        db.query(Review).delete()
        db.query(Invoice).delete()
        db.query(Appointment).delete()
        db.query(Schedule).delete()
        db.query(Barber).delete()
        db.query(Service).delete()
        db.query(CustomerProfile).delete()
        db.query(User).delete()
        db.query(Role).delete()
        db.commit()
        seed_initial_data(db)
    finally:
        db.close()
    yield


# 1. PHÂN QUYỀN ADMIN (RBAC)
@pytest.mark.parametrize(
    "headers",
    [
        {"X-Role": "customer"},
        {"X-Role": "barber"},
        {"Authorization": "Bearer customer-token"},
        {"Authorization": "Bearer barber-token"},
    ],
)
def test_admin_endpoints_reject_non_admin(headers):
    """Khách hàng hoặc Barber gọi API Admin phải nhận mã 403 Forbidden."""
    for path in (
        "/api/v1/admin/users",
        "/api/v1/admin/barbers",
        "/api/v1/admin/invoices",
        "/api/v1/admin/revenue",
        "/api/v1/admin/appointments",
    ):
        res = client.get(path, headers=headers)
        assert res.status_code == 403


# 2. QUẢN LÝ NGƯỜI DÙNG (/api/v1/admin/users)
def test_users_list_and_filters():
    res = client.get("/api/v1/admin/users", headers=ADMIN_HEADERS)
    assert res.status_code == 200
    body = res.json()
    assert body["success"] is True
    assert body["data"]["total"] == 9
    assert body["data"]["summary"]["admins"] >= 1

    filtered = client.get(
        "/api/v1/admin/users",
        params={"role": "customer", "status": "locked"},
        headers=ADMIN_HEADERS,
    )
    assert filtered.status_code == 200
    items = filtered.json()["data"]["items"]
    assert len(items) == 1
    assert items[0]["status"] == "locked"
    assert items[0]["role"] == "customer"


def test_users_crud_lifecycle():
    create_res = client.post(
        "/api/v1/admin/users",
        json={
            "full_name": "Nguyễn Minh Khôi",
            "email": "minhkhoi@barberhub.vn",
            "phone": "0909888777",
            "role": "customer",
            "status": "active",
        },
        headers=ADMIN_HEADERS,
    )
    assert create_res.status_code == 201
    created = create_res.json()["data"]
    user_id = created["id"]
    assert created["code"].startswith("USR-")

    detail_res = client.get(f"/api/v1/admin/users/{user_id}", headers=ADMIN_HEADERS)
    assert detail_res.status_code == 200
    assert detail_res.json()["data"]["email"] == "minhkhoi@barberhub.vn"

    update_res = client.put(
        f"/api/v1/admin/users/{user_id}",
        json={"full_name": "Nguyễn Minh Khôi Updated", "role": "barber"},
        headers=ADMIN_HEADERS,
    )
    assert update_res.status_code == 200
    assert update_res.json()["data"]["full_name"] == "Nguyễn Minh Khôi Updated"
    assert update_res.json()["data"]["role"] == "barber"

    role_res = client.patch(
        f"/api/v1/admin/users/{user_id}/role",
        json={"role": "customer"},
        headers=ADMIN_HEADERS,
    )
    assert role_res.status_code == 200
    assert role_res.json()["data"]["role"] == "customer"

    lock_res = client.patch(
        f"/api/v1/admin/users/{user_id}/status",
        json={"status": "locked"},
        headers=ADMIN_HEADERS,
    )
    assert lock_res.status_code == 200
    assert lock_res.json()["data"]["status"] == "locked"

    del_res = client.delete(f"/api/v1/admin/users/{user_id}", headers=ADMIN_HEADERS)
    assert del_res.status_code == 200
    assert client.get(f"/api/v1/admin/users/{user_id}", headers=ADMIN_HEADERS).status_code == 404


def test_deleting_barber_user_removes_profile_and_preserves_history():
    db = SessionLocal()
    try:
        user = db.query(User).join(Role).filter(Role.role_name == "barber").first()
        barber = user.barber
        appointment = db.query(Appointment).filter(
            Appointment.barber_id == barber.barber_id
        ).first()
        assert appointment is not None
        user_id = user.user_id
        barber_id = barber.barber_id
        appointment_id = appointment.appointment_id

        review = Review(
            customer_id=appointment.customer_id,
            barber_id=barber_id,
            appointment_id=appointment_id,
            rating=5,
            comment="Đánh giá mẫu trước khi xóa tài khoản",
        )
        schedule = Schedule(
            barber_id=barber_id,
            work_date=date(2026, 12, 3),
            start_time=time(9, 0),
            end_time=time(18, 0),
        )
        db.add_all([review, schedule])
        db.commit()
        review_id = review.review_id
    finally:
        db.close()

    response = client.delete(
        f"/api/v1/admin/users/{user_id}",
        headers=ADMIN_HEADERS,
    )
    assert response.status_code == 200

    db = SessionLocal()
    try:
        assert db.query(User).filter(User.user_id == user_id).first() is None
        assert db.query(Barber).filter(Barber.barber_id == barber_id).first() is None
        assert db.query(Schedule).filter(Schedule.barber_id == barber_id).count() == 0

        saved_appointment = db.query(Appointment).filter(
            Appointment.appointment_id == appointment_id
        ).first()
        saved_review = db.query(Review).filter(Review.review_id == review_id).first()
        assert saved_appointment is not None
        assert saved_appointment.barber_id is None
        assert saved_review is not None
        assert saved_review.barber_id is None
    finally:
        db.close()


def test_users_validation_and_self_protection():
    # Trùng email
    dup_email = client.post(
        "/api/v1/admin/users",
        json={
            "full_name": "Trùng Email",
            "email": "customer@example.com",
            "phone": "0999000111",
            "role": "customer",
        },
        headers=ADMIN_HEADERS,
    )
    assert dup_email.status_code == 400

    # Trùng SĐT
    dup_phone = client.post(
        "/api/v1/admin/users",
        json={
            "full_name": "Trùng SĐT",
            "email": "unique@gmail.com",
            "phone": "0987654321",
            "role": "customer",
        },
        headers=ADMIN_HEADERS,
    )
    assert dup_phone.status_code == 400

    # Không cho tự khóa hoặc tự xóa Admin đang đăng nhập (ID=1)
    assert (
        client.patch(
            "/api/v1/admin/users/1/status",
            json={"status": "locked"},
            headers=ADMIN_HEADERS,
        ).status_code
        == 400
    )
    assert client.delete("/api/v1/admin/users/1", headers=ADMIN_HEADERS).status_code == 400


# 3. QUẢN LÝ BARBER (/api/v1/admin/barbers)
def test_barbers_crud_and_validation():
    list_res = client.get("/api/v1/admin/barbers", params={"search": "Nam"}, headers=ADMIN_HEADERS)
    assert list_res.status_code == 200
    assert list_res.json()["data"]["total"] >= 1

    create_res = client.post(
        "/api/v1/admin/barbers",
        json={
            "full_name": "Đỗ Tuấn Kiệt",
            "phone": "0966112233",
            "specialty": "Crop & Texture Fade",
            "experience_years": 4,
            "shift": "09:00 - 18:00",
            "commission_rate": 36,
            "status": "available",
        },
        headers=ADMIN_HEADERS,
    )
    assert create_res.status_code == 201
    barber_id = create_res.json()["data"]["id"]

    dup_res = client.post(
        "/api/v1/admin/barbers",
        json={
            "full_name": "Barber Trùng SĐT",
            "phone": "0966112233",
            "specialty": "Fade",
        },
        headers=ADMIN_HEADERS,
    )
    assert dup_res.status_code == 400

    upd_res = client.put(
        f"/api/v1/admin/barbers/{barber_id}",
        json={"experience_years": 6, "commission_rate": 42},
        headers=ADMIN_HEADERS,
    )
    assert upd_res.status_code == 200
    assert upd_res.json()["data"]["experience_years"] == 6
    assert upd_res.json()["data"]["commission_rate"] == 42

    st_res = client.patch(
        f"/api/v1/admin/barbers/{barber_id}/status",
        json={"status": "busy"},
        headers=ADMIN_HEADERS,
    )
    assert st_res.status_code == 200
    assert st_res.json()["data"]["status"] == "busy"

    assert client.delete(f"/api/v1/admin/barbers/{barber_id}", headers=ADMIN_HEADERS).status_code == 200
    assert client.get(f"/api/v1/admin/barbers/{barber_id}", headers=ADMIN_HEADERS).status_code == 404


# 4. QUẢN LÝ HÓA ĐƠN (/api/v1/admin/invoices)
def test_invoices_crud_and_total_calculation():
    list_res = client.get("/api/v1/admin/invoices", params={"status": "paid"}, headers=ADMIN_HEADERS)
    assert list_res.status_code == 200
    assert all(i["payment_status"] == "paid" for i in list_res.json()["data"]["items"])

    create_res = client.post(
        "/api/v1/admin/invoices",
        json={
            "appointment_code": "BK-2026-200",
            "customer_name": "Trần Minh Đức",
            "customer_phone": "0911223344",
            "barber_name": "Nguyễn Hoàng Nam",
            "items": [
                {"service_name": "Cắt Tóc Thương Gia", "quantity": 2, "unit_price": 120000},
                {"service_name": "Cạo Râu Khăn Nóng", "quantity": 1, "unit_price": 80000},
            ],
            "discount": 20000,
            "payment_method": "transfer",
            "payment_status": "unpaid",
            "notes": "Khách hẹn thanh toán quầy",
        },
        headers=ADMIN_HEADERS,
    )
    assert create_res.status_code == 201
    inv = create_res.json()["data"]
    assert inv["subtotal"] == 320000
    assert inv["total"] == 300000

    patch_res = client.patch(
        f"/api/v1/admin/invoices/{inv['id']}/status",
        json={"payment_status": "paid", "payment_method": "card", "notes": "Đã quẹt thẻ"},
        headers=ADMIN_HEADERS,
    )
    assert patch_res.status_code == 200
    assert patch_res.json()["data"]["payment_status"] == "paid"
    assert patch_res.json()["data"]["payment_method"] == "card"

    assert client.delete(f"/api/v1/admin/invoices/{inv['id']}", headers=ADMIN_HEADERS).status_code == 200
    assert client.get(f"/api/v1/admin/invoices/{inv['id']}", headers=ADMIN_HEADERS).status_code == 404


# 5. THỐNG KÊ DOANH THU (/api/v1/admin/revenue)
@pytest.mark.parametrize("period", ["7d", "month", "quarter", "year"])
def test_revenue_statistics_all_periods(period):
    res = client.get("/api/v1/admin/revenue", params={"period": period}, headers=ADMIN_HEADERS)
    assert res.status_code == 200
    data = res.json()["data"]
    assert data["period"] == period
    assert data["kpis"]["total_revenue"] > 0
    assert data["kpis"]["total_invoices"] > 0
    assert len(data["chart_data"]) > 0
    assert sum(s["percent"] for s in data["by_service"]) == 100
    assert sum(p["percent"] for p in data["by_payment_method"]) == 100
    assert len(data["by_barber"]) == 5


def test_revenue_stats_alias():
    res = client.get("/api/v1/admin/revenue/stats", params={"period": "month"}, headers=ADMIN_HEADERS)
    assert res.status_code == 200
    assert res.json()["data"]["period"] == "month"


# 6. QUẢN LÝ LỊCH HẸN (/api/v1/admin/appointments)
def test_appointments_crud_and_conflict():
    list_res = client.get("/api/v1/admin/appointments", headers=ADMIN_HEADERS)
    assert list_res.status_code == 200
    assert list_res.json()["data"]["total"] == 5

    create_res = client.post(
        "/api/v1/admin/appointments",
        json={
            "customer_name": "Phạm Hoàng Long",
            "customer_phone": "0933445566",
            "barber_name": "Nguyễn Hoàng Nam",
            "service_name": "Combo Đế Vương 7 Bước",
            "date": "2026-11-28",
            "time": "15:00",
            "price": 220000,
            "status": "pending",
        },
        headers=ADMIN_HEADERS,
    )
    assert create_res.status_code == 201
    app_id = create_res.json()["data"]["id"]

    conflict_res = client.post(
        "/api/v1/admin/appointments",
        json={
            "customer_name": "Khách Trùng Giờ",
            "customer_phone": "0944556677",
            "barber_name": "Nguyễn Hoàng Nam",
            "service_name": "Cắt Tóc Thương Gia",
            "date": "2026-11-28",
            "time": "15:00",
            "price": 120000,
        },
        headers=ADMIN_HEADERS,
    )
    assert conflict_res.status_code == 400

    upd_res = client.put(
        f"/api/v1/admin/appointments/{app_id}",
        json={"time": "16:00", "notes": "Đổi sang 16h"},
        headers=ADMIN_HEADERS,
    )
    assert upd_res.status_code == 200
    assert upd_res.json()["data"]["time"] == "16:00"

    patch_res = client.patch(
        f"/api/v1/admin/appointments/{app_id}/status",
        json={"status": "confirmed"},
        headers=ADMIN_HEADERS,
    )
    assert patch_res.status_code == 200
    assert patch_res.json()["data"]["status"] == "confirmed"

    assert client.delete(f"/api/v1/admin/appointments/{app_id}", headers=ADMIN_HEADERS).status_code == 200
    assert client.get(f"/api/v1/admin/appointments/{app_id}", headers=ADMIN_HEADERS).status_code == 404
