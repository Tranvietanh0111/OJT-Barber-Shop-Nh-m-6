"""Bộ test cho các router Auth (/api/v1/auth), Appointments (/api/v1/appointments) và Schedules (/api/v1/schedules) trên DB."""
import pytest
from fastapi.testclient import TestClient

from app.core.database import Base, SessionLocal, engine
from app.core.seed import seed_initial_data
from app.main import app
from app.models.appointment import Appointment
from app.models.barber import Barber
from app.models.invoice import Invoice
from app.models.review import Review
from app.models.role import Role
from app.models.schedule import Schedule
from app.models.service import Service
from app.models.user import User

client = TestClient(app)


@pytest.fixture(autouse=True)
def reset_db():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        db.query(Review).delete()
        db.query(Invoice).delete()
        db.query(Appointment).delete()
        db.query(Schedule).delete()
        db.query(Barber).delete()
        db.query(Service).delete()
        db.query(User).delete()
        db.query(Role).delete()
        db.commit()
        seed_initial_data(db)
    finally:
        db.close()
    yield


def test_register_and_immediately_login():
    """Người dùng đăng ký mới được lưu vào bảng `users` và đăng nhập được ngay."""
    chk1 = client.get("/api/v1/auth/check-email", params={"email": "newuser@example.com"})
    assert chk1.status_code == 200
    assert chk1.json()["data"]["available"] is True

    reg = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Nguyễn Khách Mới",
            "email": "newuser@example.com",
            "phone": "0912000111",
            "password": "Password123",
        },
    )
    assert reg.status_code == 201

    dup = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Trùng Email",
            "email": "newuser@example.com",
            "phone": "0912000222",
            "password": "Password123",
        },
    )
    assert dup.status_code == 409

    chk2 = client.get("/api/v1/auth/check-email", params={"email": "newuser@example.com"})
    assert chk2.json()["data"]["available"] is False

    login_res = client.post(
        "/api/v1/auth/login",
        json={"email": "newuser@example.com", "password": "Password123"},
    )
    assert login_res.status_code == 200
    token = login_res.json()["data"]["access_token"]
    assert login_res.json()["data"]["user"]["role"] == "customer"

    me_res = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me_res.status_code == 200
    assert me_res.json()["data"]["email"] == "newuser@example.com"


def test_customer_profile_updates_the_authenticated_user():
    client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Khách Hàng",
            "email": "profile@example.com",
            "phone": "0912000111",
            "password": "Password123",
        },
    )
    login_res = client.post(
        "/api/v1/auth/login",
        json={"email": "profile@example.com", "password": "Password123"},
    )
    token = login_res.json()["data"]["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    unauthenticated = client.get("/api/v1/customer/profile")
    assert unauthenticated.status_code == 401

    profile = client.get("/api/v1/customer/profile", headers=headers)
    assert profile.status_code == 200
    assert profile.json()["data"]["email"] == "profile@example.com"

    updated = client.put(
        "/api/v1/customer/profile",
        headers=headers,
        json={"full_name": "Tên Đã Sửa", "phone": "0912000222"},
    )
    assert updated.status_code == 200
    assert updated.json()["data"]["full_name"] == "Tên Đã Sửa"

    db = SessionLocal()
    try:
        saved_user = db.query(User).filter(User.email == "profile@example.com").one()
        assert saved_user.full_name == "Tên Đã Sửa"
        assert saved_user.phone == "0912000222"
    finally:
        db.close()


def test_login_invalid_and_forgot_password():
    bad = client.post("/api/v1/auth/login", json={"email": "admin@example.com", "password": "wrongpassword"})
    assert bad.status_code == 401

    ok_fp = client.post("/api/v1/auth/forgot-password", json={"email": "admin@example.com"})
    assert ok_fp.status_code == 200

    miss_fp = client.post("/api/v1/auth/forgot-password", json={"email": "nobody@example.com"})
    assert miss_fp.status_code == 404


def test_public_booking_and_schedules_sync():
    """Đặt lịch công khai lưu vào bảng `appointments`, tự khóa slot và cho phép hủy lịch."""
    create_res = client.post(
        "/api/v1/appointments",
        json={
            "customer_name": "Khách Vãng Lai",
            "customer_phone": "0988111222",
            "barber_name": "Nguyễn Hoàng Nam",
            "service_name": "Cắt Tóc Thương Gia",
            "date": "2026-12-05",
            "time": "10:00",
            "price": 120000,
        },
    )
    assert create_res.status_code == 201
    app_id = create_res.json()["data"]["id"]

    slots_res = client.get(
        "/api/v1/schedules/available-slots",
        params={"barber_name": "Nguyễn Hoàng Nam", "date": "2026-12-05"},
    )
    assert slots_res.status_code == 200
    slot_10 = next(s for s in slots_res.json()["data"]["slots"] if s["time"] == "10:00")
    assert slot_10["available"] is False

    cancel_res = client.patch(f"/api/v1/appointments/{app_id}/cancel")
    assert cancel_res.status_code == 200
    assert cancel_res.json()["data"]["status"] == "cancelled"

    slots_after = client.get(
        "/api/v1/schedules/available-slots",
        params={"barber_name": "Nguyễn Hoàng Nam", "date": "2026-12-05"},
    )
    slot_10_after = next(s for s in slots_after.json()["data"]["slots"] if s["time"] == "10:00")
    assert slot_10_after["available"] is True
