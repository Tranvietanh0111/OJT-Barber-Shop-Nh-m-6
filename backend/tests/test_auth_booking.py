"""Bộ test cho các router Auth (/api/v1/auth), Appointments (/api/v1/appointments) và Schedules (/api/v1/schedules) trên DB."""
import pytest
from fastapi.testclient import TestClient

from app.core.database import Base, SessionLocal, engine
from app.core.seed import ensure_barber_accounts, seed_initial_data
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
        db.query(CustomerProfile).delete()
        db.query(User).delete()
        db.query(Role).delete()
        db.commit()
        seed_initial_data(db)
    finally:
        db.close()
    yield


def test_seeded_barbers_have_matching_user_accounts():
    db = SessionLocal()
    try:
        barbers = db.query(Barber).all()
        barber_role = db.query(Role).filter(Role.role_name == "barber").first()
        barber_users = db.query(User).filter(User.role_id == barber_role.role_id).all()

        assert len(barbers) == 5
        assert len(barber_users) == len(barbers)
        assert all(barber.user_id for barber in barbers)
        assert {barber.user_id for barber in barbers} == {user.user_id for user in barber_users}
        assert all(barber.user.full_name == barber.full_name for barber in barbers)
    finally:
        db.close()


def test_seed_repairs_unlinked_barbers_without_creating_duplicates():
    db = SessionLocal()
    try:
        barber_role = db.query(Role).filter(Role.role_name == "barber").first()
        unlinked_barber = Barber(
            full_name="Barber Chưa Liên Kết",
            phone="0966112233",
        )
        user_without_profile = User(
            username="barber_without_profile",
            password_hash="sample-hash",
            full_name="Barber Chưa Có Hồ Sơ",
            email="profile.missing@barberhub.vn",
            role_id=barber_role.role_id,
        )
        db.add_all([unlinked_barber, user_without_profile])
        db.commit()

        roles = {role.role_name: role for role in db.query(Role).all()}
        ensure_barber_accounts(db, roles)
        db.refresh(unlinked_barber)
        db.refresh(user_without_profile)

        assert unlinked_barber.user.role.role_name == "barber"
        assert unlinked_barber.user.full_name == unlinked_barber.full_name
        assert unlinked_barber.user.email
        assert user_without_profile.barber is not None
        assert user_without_profile.barber.user_id == user_without_profile.user_id

        barber_count = db.query(Barber).count()
        user_count = db.query(User).count()
        ensure_barber_accounts(db, roles)
        assert db.query(Barber).count() == barber_count
        assert db.query(User).count() == user_count
    finally:
        db.close()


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

    profile_update = client.put(
        "/api/v1/customer/profile",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "full_name": "Nguyễn Khách Mới",
            "phone": "0912000111",
            "avatar": "https://example.com/avatar.png",
            "birthday": "2000-01-02",
            "address": "Hà Nội",
        },
    )
    assert profile_update.status_code == 200
    assert profile_update.json()["data"]["address"] == "Hà Nội"

    profile_read = client.get(
        "/api/v1/customer/profile",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert profile_read.status_code == 200
    assert profile_read.json()["data"]["avatar"] == "https://example.com/avatar.png"
    assert profile_read.json()["data"]["birthday"] == "2000-01-02"

    me_res = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me_res.status_code == 200
    assert me_res.json()["data"]["email"] == "newuser@example.com"

    wrong_old = client.put(
        "/api/v1/auth/change-password",
        headers={"Authorization": f"Bearer {token}"},
        json={"old_password": "sai123", "new_password": "MatMoi123"},
    )
    assert wrong_old.status_code == 400
    assert wrong_old.json()["detail"]["error"]["code"] == "INVALID_OLD_PASSWORD"

    changed = client.put(
        "/api/v1/auth/change-password",
        headers={"Authorization": f"Bearer {token}"},
        json={"old_password": "Password123", "new_password": "MatMoi123"},
    )
    assert changed.status_code == 200

    old_login = client.post(
        "/api/v1/auth/login",
        json={"email": "newuser@example.com", "password": "Password123"},
    )
    assert old_login.status_code == 401

    new_login = client.post(
        "/api/v1/auth/login",
        json={"email": "newuser@example.com", "password": "MatMoi123"},
    )
    assert new_login.status_code == 200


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
    booking_code = create_res.json()["data"]["code"]

    lookup_phone = client.get(
        "/api/v1/appointments/lookup",
        params={"query": "0988111222"},
    )
    assert lookup_phone.status_code == 200
    assert lookup_phone.json()["data"]["items"][0]["id"] == app_id

    lookup_code = client.get(
        "/api/v1/appointments/lookup",
        params={"query": f"#{booking_code}"},
    )
    assert lookup_code.status_code == 200
    assert lookup_code.json()["data"]["items"][0]["id"] == app_id

    slots_res = client.get(
        "/api/v1/schedules/available-slots",
        params={"barber_name": "Nguyễn Hoàng Nam", "date": "2026-12-05"},
    )
    assert slots_res.status_code == 200
    slot_10 = next(s for s in slots_res.json()["data"]["slots"] if s["time"] == "10:00")
    assert slot_10["available"] is False

    invalid_cancel_res = client.patch(
        f"/api/v1/appointments/{app_id}/cancel",
        params={"phone": "0911111111", "code": booking_code},
    )
    assert invalid_cancel_res.status_code == 403

    cancel_res = client.patch(
        f"/api/v1/appointments/{app_id}/cancel",
        params={"phone": "0988111222", "code": booking_code},
    )
    assert cancel_res.status_code == 200
    assert cancel_res.json()["data"]["status"] == "cancelled"

    slots_after = client.get(
        "/api/v1/schedules/available-slots",
        params={"barber_name": "Nguyễn Hoàng Nam", "date": "2026-12-05"},
    )
    slot_10_after = next(s for s in slots_after.json()["data"]["slots"] if s["time"] == "10:00")
    assert slot_10_after["available"] is True


def test_customer_review_requires_completed_booking_and_persists():
    register = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Khách Đánh Giá",
            "email": "reviewer@example.com",
            "phone": "0912000333",
            "password": "Password123",
        },
    )
    assert register.status_code == 201
    login = client.post(
        "/api/v1/auth/login",
        json={"email": "reviewer@example.com", "password": "Password123"},
    )
    token = login.json()["data"]["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    booking = client.post(
        "/api/v1/appointments",
        json={
            "customer_name": "Khách Đánh Giá",
            "customer_phone": "0912000333",
            "barber_name": "Nguyễn Hoàng Nam",
            "service_name": "Cắt Tóc Nam Chuẩn Barber",
            "date": "2026-12-06",
            "time": "10:00",
            "price": 120000,
        },
    )
    assert booking.status_code == 201
    appointment_id = booking.json()["data"]["id"]
    review_payload = {
        "appointment_id": appointment_id,
        "rating": 5,
        "comment": "Dịch vụ tốt và thợ cắt rất tỉ mỉ.",
    }

    before_complete = client.post(
        "/api/v1/customer/reviews",
        headers=headers,
        json=review_payload,
    )
    assert before_complete.status_code == 400

    db = SessionLocal()
    try:
        db.query(Appointment).filter(
            Appointment.appointment_id == appointment_id
        ).update({"status": "completed"})
        db.commit()
    finally:
        db.close()

    created = client.post(
        "/api/v1/customer/reviews",
        headers=headers,
        json=review_payload,
    )
    assert created.status_code == 201
    assert created.json()["data"]["appointment_id"] == appointment_id

    reviews = client.get(
        "/api/v1/customer/reviews",
        headers=headers,
        params={"mine_only": "true"},
    )
    assert reviews.status_code == 200
    assert reviews.json()["data"]["items"][0]["appointment_id"] == appointment_id

    duplicate = client.post(
        "/api/v1/customer/reviews",
        headers=headers,
        json=review_payload,
    )
    assert duplicate.status_code == 409
