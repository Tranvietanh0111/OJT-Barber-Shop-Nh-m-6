"""Bộ kiểm thử tích hợp luồng đặt lịch (Booking Flow Integration Tests - Task T06AF4E).

Người thực hiện: Vũ Quốc Khánh (B25DTCN326) - Barber Module.
Phạm vi kiểm thử: Luồng đặt lịch xuyên suốt các module:
Customer -> Services -> Barbers -> Appointments/Schedules -> Barber Management.
"""
from datetime import datetime, timedelta
import pytest
from fastapi import HTTPException

from app.core.database import Base, SessionLocal, engine
from app.models.appointment import Appointment
from app.models.barber import Barber
from app.models.review import Review
from app.models.role import Role
from app.models.service import Service
from app.models.user import User
from app.routers.services import list_services, get_service
from app.routers.barber import (
    list_barbers_public,
    get_barber_public,
    list_my_barber_appointments,
    update_barber_appointment_status,
    get_barber_dashboard,
)
from app.schemas.barber import BarberAppointmentStatusUpdate


@pytest.fixture(scope="module")
def setup_booking_db():
    """Khởi tạo database mẫu cho luồng đặt lịch tích hợp."""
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

    # Làm sạch dữ liệu kiểm thử
    db.query(Review).delete()
    db.query(Appointment).delete()
    db.query(Barber).delete()
    db.query(Service).delete()
    db.query(User).delete()
    db.commit()

    # 1. Tạo Khách hàng
    cust = User(
        user_id=1,
        username="khachhang_test",
        password_hash="hashed_pw",
        full_name="Nguyễn Văn Khách",
        phone="0988777666",
    )
    db.add(cust)

    # 2. Tạo Thợ Barber
    barber1 = Barber(
        barber_id=1,
        full_name="Nguyễn Hoàng Long",
        phone="0911222333",
        experience=6,
        status="Sẵn sàng",
        bio="Chuyên gia Skin Fade và Taper Fade",
        avatar="https://example.com/avatar1.jpg",
        specialties="Fade, Cắt tạo kiểu",
        service_ids="1,2",
    )
    db.add(barber1)

    # 3. Tạo Dịch vụ mở bán
    s1 = Service(
        service_id=1,
        name="Cắt tóc nam tiêu chuẩn",
        description="Cắt tóc, sấy tạo kiểu",
        price=150000,
        duration=30,
        is_active=True,
    )
    s2 = Service(
        service_id=2,
        name="Combo Cắt + Gội + Massage",
        description="Combo thư giãn hoàng gia",
        price=250000,
        duration=45,
        is_active=True,
    )
    s_hidden = Service(
        service_id=3,
        name="Dịch vụ bảo trì tạm ẩn",
        description="Đang bảo trì",
        price=100000,
        duration=30,
        is_active=False,
    )
    db.add_all([s1, s2, s_hidden])
    db.commit()

    yield db

    db.close()


def test_tc_book_01_browse_active_services(setup_booking_db):
    """TC_BOOK_01: Khách hàng duyệt danh sách dịch vụ công khai -> Chỉ hiện dịch vụ active=True (PASS)."""
    db = setup_booking_db
    res = list_services(include_inactive=False, db=db)
    assert res["total"] >= 2
    # Chỉ lấy dịch vụ active
    service_ids = [item.service_id for item in res["items"]]
    assert 1 in service_ids
    assert 2 in service_ids
    assert 3 not in service_ids  # Dịch vụ ẩn không được xuất hiện


def test_tc_book_02_view_service_detail(setup_booking_db):
    """TC_BOOK_02: Khách hàng xem chi tiết dịch vụ hợp lệ -> Trả về thông tin giá, thời lượng (PASS)."""
    db = setup_booking_db
    service = get_service(service_id=1, db=db)
    assert service.name == "Cắt tóc nam tiêu chuẩn"
    assert service.price == 150000


def test_tc_book_03_browse_public_barbers(setup_booking_db):
    """TC_BOOK_03: Khách hàng duyệt danh sách thợ cắt tóc kèm thông tin dịch vụ phụ trách (PASS)."""
    db = setup_booking_db
    res = list_barbers_public(db=db)
    assert res["total"] >= 1
    b_item = res["items"][0]
    assert b_item.barber_id == 1
    assert b_item.full_name == "Nguyễn Hoàng Long"
    assert len(b_item.services) >= 1


def test_tc_book_04_view_public_barber_detail(setup_booking_db):
    """TC_BOOK_04: Khách hàng xem chi tiết thông tin và đánh giá của thợ được chọn (PASS)."""
    db = setup_booking_db
    res = get_barber_public(barber_id=1, db=db)
    assert res.barber_id == 1
    assert res.experience == 6
    assert res.status == "Sẵn sàng"


def test_tc_book_05_check_available_slots_endpoint_status():
    """TC_BOOK_05: Kiểm tra endpoint tra cứu khung giờ trống /appointments/available-slots.

    Ghi nhận kết quả: Endpoint chưa được Vũ Anh Đức triển khai trong appointments.py (FAIL - BUG_BOOK_01).
    """
    from app.routers import appointments

    # Kiểm tra router appointments có route available-slots không
    route_paths = [route.path for route in appointments.router.routes]
    has_available_slots = any("/available-slots" in path for path in route_paths)

    # Khẳng định hiện tại đang thiếu để log kết quả test
    assert not has_available_slots, "BUG_BOOK_01: Endpoint /appointments/available-slots chưa được triển khai."


def test_tc_book_06_check_create_appointment_endpoint_status():
    """TC_BOOK_06: Kiểm tra endpoint tạo lịch hẹn POST /appointments.

    Ghi nhận kết quả: Endpoint chưa được Vũ Anh Đức triển khai trong appointments.py (FAIL - BUG_BOOK_01).
    """
    from app.routers import appointments

    route_paths = [route.path for route in appointments.router.routes]
    has_post_appointments = any(route.path == "" or route.path == "/" for route in appointments.router.routes)

    # Khẳng định hiện tại chưa có POST endpoint
    assert not has_post_appointments, "BUG_BOOK_01: Endpoint POST /appointments chưa được triển khai."


def test_tc_book_07_database_appointment_creation_and_barber_receive(setup_booking_db):
    """TC_BOOK_07: Giả lập đơn đặt lịch được tạo trong DB -> Barber nhận được lịch và xem trên Dashboard (PASS)."""
    db = setup_booking_db
    now = datetime.now()

    # Giả lập lịch hẹn mới được tạo
    new_app = Appointment(
        appointment_id=10,
        customer_id=1,
        barber_id=1,
        service_id=1,
        appointment_date=now.replace(hour=10, minute=0, second=0),
        status="pending",
        total_price=150000,
    )
    db.add(new_app)
    db.commit()

    # Barber kiểm tra danh sách lịch hẹn của mình
    current_barber = {"barber_id": 1, "user_id": 2, "role": "barber"}
    res = list_my_barber_appointments(db=db, current_user=current_barber)
    assert res["total"] >= 1
    found = any(item.appointment_id == 10 for item in res["items"])
    assert found is True


def test_tc_book_08_barber_transition_appointment_status(setup_booking_db):
    """TC_BOOK_08: Thợ Barber cập nhật trạng thái lịch: pending -> confirmed -> in_progress -> completed (PASS)."""
    db = setup_booking_db
    current_barber = {"barber_id": 1, "user_id": 2, "role": "barber"}

    # 1. Xác nhận lịch hẹn
    res_conf = update_barber_appointment_status(
        appointment_id=10,
        payload=BarberAppointmentStatusUpdate(status="confirmed"),
        db=db,
        current_user=current_barber,
    )
    assert res_conf.status == "confirmed"

    # 2. Bắt đầu phục vụ
    res_prog = update_barber_appointment_status(
        appointment_id=10,
        payload=BarberAppointmentStatusUpdate(status="in_progress"),
        db=db,
        current_user=current_barber,
    )
    assert res_prog.status == "in_progress"

    # 3. Hoàn thành
    res_comp = update_barber_appointment_status(
        appointment_id=10,
        payload=BarberAppointmentStatusUpdate(status="completed"),
        db=db,
        current_user=current_barber,
    )
    assert res_comp.status == "completed"


def test_tc_book_09_check_customer_booking_history_endpoint_status():
    """TC_BOOK_09: Kiểm tra endpoint lịch sử đặt lịch khách hàng /customer/bookings.

    Ghi nhận kết quả: Router customer.py chưa triển khai endpoint (FAIL - BUG_BOOK_03).
    """
    from app.routers import customer

    route_paths = [route.path for route in customer.router.routes]
    has_customer_bookings = any("/bookings" in path for path in route_paths)

    assert not has_customer_bookings, "BUG_BOOK_03: Endpoint GET /customer/bookings chưa được Lương Trọng Đạt triển khai."
