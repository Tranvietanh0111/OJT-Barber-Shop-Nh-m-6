"""Bộ test cho các router Auth (/api/v1/auth), Appointments (/api/v1/appointments) và Schedules (/api/v1/schedules)."""
from copy import deepcopy
import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.routers import admin_appointments, admin_users, auth

client = TestClient(app)

_ORIG_AUTH = deepcopy(auth.AUTH_ACCOUNTS)
_ORIG_APPS = deepcopy(admin_appointments.APPOINTMENTS_DB)
_ORIG_USERS = deepcopy(admin_users.USERS_DB)


@pytest.fixture(autouse=True)
def reset_stores():
    auth.AUTH_ACCOUNTS[:] = deepcopy(_ORIG_AUTH)
    admin_appointments.APPOINTMENTS_DB[:] = deepcopy(_ORIG_APPS)
    admin_users.USERS_DB[:] = deepcopy(_ORIG_USERS)
    yield


def test_register_and_immediately_login():
    """Người dùng đăng ký mới xong có thể đăng nhập ngay lập tức và gọi /auth/me."""
    # Check email available
    chk1 = client.get("/api/v1/auth/check-email", params={"email": "newuser@example.com"})
    assert chk1.status_code == 200
    assert chk1.json()["data"]["available"] is True

    # Register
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

    # Duplicate email -> 409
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

    # Check email now taken
    chk2 = client.get("/api/v1/auth/check-email", params={"email": "newuser@example.com"})
    assert chk2.json()["data"]["available"] is False

    # Login immediately with newly registered account
    login_res = client.post(
        "/api/v1/auth/login",
        json={"email": "newuser@example.com", "password": "Password123"},
    )
    assert login_res.status_code == 200
    token = login_res.json()["data"]["access_token"]
    assert login_res.json()["data"]["user"]["role"] == "customer"

    # /auth/me with JWT
    me_res = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me_res.status_code == 200
    assert me_res.json()["data"]["email"] == "newuser@example.com"


def test_login_invalid_and_forgot_password():
    bad = client.post("/api/v1/auth/login", json={"email": "admin@example.com", "password": "wrongpassword"})
    assert bad.status_code == 401

    ok_fp = client.post("/api/v1/auth/forgot-password", json={"email": "admin@example.com"})
    assert ok_fp.status_code == 200

    miss_fp = client.post("/api/v1/auth/forgot-password", json={"email": "nobody@example.com"})
    assert miss_fp.status_code == 404


def test_public_booking_and_schedules_sync():
    """Đặt lịch công khai tự khóa slot trên /schedules/available-slots và cho phép hủy lịch."""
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

    # Slot 10:00 giờ đã bị khóa
    slots_res = client.get(
        "/api/v1/schedules/available-slots",
        params={"barber_name": "Nguyễn Hoàng Nam", "date": "2026-12-05"},
    )
    assert slots_res.status_code == 200
    slot_10 = next(s for s in slots_res.json()["data"]["slots"] if s["time"] == "10:00")
    assert slot_10["available"] is False

    # Hủy lịch -> slot 10:00 trống trở lại
    cancel_res = client.patch(f"/api/v1/appointments/{app_id}/cancel")
    assert cancel_res.status_code == 200
    assert cancel_res.json()["data"]["status"] == "cancelled"

    slots_after = client.get(
        "/api/v1/schedules/available-slots",
        params={"barber_name": "Nguyễn Hoàng Nam", "date": "2026-12-05"},
    )
    slot_10_after = next(s for s in slots_after.json()["data"]["slots"] if s["time"] == "10:00")
    assert slot_10_after["available"] is True
