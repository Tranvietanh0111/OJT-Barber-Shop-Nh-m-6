"""Bộ unit test kiểm tra toàn diện API Khách hàng (Customer Module) – Phụ trách: Lương Trọng Đạt."""
from copy import deepcopy
from datetime import datetime, timedelta, timezone

from fastapi import HTTPException
from fastapi.security import HTTPAuthorizationCredentials
import jwt
import pytest

from app.core.config import settings
from app.routers.customer import (
    CUSTOMER_BOOKINGS_DB,
    CUSTOMER_INVOICES_DB,
    CUSTOMER_REVIEWS_DB,
    CUSTOMERS_DB,
    CustomerProfileUpdateRequest,
    CustomerReviewCreateRequest,
    create_customer_review,
    get_customer_booking_detail,
    get_customer_invoice_detail,
    get_customer_profile,
    list_customer_bookings,
    list_customer_invoices,
    list_customer_reviews,
    require_customer,
    update_customer_profile,
)


@pytest.fixture(autouse=True)
def reset_customer_mock_dbs():
    """Khôi phục dữ liệu mẫu in-memory sau mỗi test để đảm bảo độc lập."""
    customers_snap = deepcopy(CUSTOMERS_DB)
    bookings_snap = deepcopy(CUSTOMER_BOOKINGS_DB)
    invoices_snap = deepcopy(CUSTOMER_INVOICES_DB)
    reviews_snap = deepcopy(CUSTOMER_REVIEWS_DB)

    yield

    CUSTOMERS_DB[:] = customers_snap
    CUSTOMER_BOOKINGS_DB[:] = bookings_snap
    CUSTOMER_INVOICES_DB[:] = invoices_snap
    CUSTOMER_REVIEWS_DB[:] = reviews_snap


def _make_bearer(token: str) -> HTTPAuthorizationCredentials:
    return HTTPAuthorizationCredentials(scheme="Bearer", credentials=token)


def _make_jwt(payload: dict) -> str:
    return jwt.encode(payload, settings.SECRET_KEY, algorithm=settings.ALGORITHM)


# ============================================================================
# 1. KIỂM TRA PHÂN QUYỀN & XÁC THỰC CUSTOMER (require_customer)
# ============================================================================


def test_require_customer_default_and_header_switch():
    """Mặc định trả về khách hàng ID=4; truyền X-Customer-Id=5 trả về khách hàng 5."""
    c4 = require_customer(credentials=None, x_role="customer", x_customer_id=None)
    assert c4["id"] == 4
    assert c4["full_name"] == "Hoàng Gia Huy"

    c5 = require_customer(credentials=None, x_role="customer", x_customer_id=5)
    assert c5["id"] == 5
    assert c5["full_name"] == "Đặng Quang Vinh"


def test_require_customer_demo_token_allowed():
    """Token demo dành cho customer vẫn hợp lệ và hỗ trợ X-Customer-Id."""
    c5 = require_customer(
        credentials=_make_bearer("demo-customer-token"),
        x_role=None,
        x_customer_id=5,
    )
    assert c5["id"] == 5


def test_require_customer_valid_jwt():
    """JWT hợp lệ với role='customer' và sub='5' trả về đúng khách hàng 5."""
    token = _make_jwt(
        {
            "sub": "5",
            "role": "customer",
            "exp": datetime.now(timezone.utc) + timedelta(minutes=30),
        }
    )
    customer = require_customer(credentials=_make_bearer(token), x_role=None, x_customer_id=None)
    assert customer["id"] == 5
    assert customer["email"] == "quangvinh@gmail.com"


def test_require_customer_rejects_non_customer_role_header():
    """Header X-Role khác customer bị chặn với mã 403 Forbidden."""
    with pytest.raises(HTTPException) as exc_info:
        require_customer(credentials=None, x_role="barber", x_customer_id=None)
    assert exc_info.value.status_code == 403
    assert exc_info.value.detail["error"]["code"] == "FORBIDDEN"


def test_require_customer_rejects_admin_or_barber_token():
    """Token của admin/barber bị chặn với mã 403 Forbidden."""
    for bad_token in ("admin-token", "demo-admin-token", "barber-token", "demo-barber-token"):
        with pytest.raises(HTTPException) as exc_info:
            require_customer(credentials=_make_bearer(bad_token), x_role=None, x_customer_id=None)
        assert exc_info.value.status_code == 403


def test_require_customer_rejects_invalid_jwt():
    """JWT sai chữ ký hoặc không hợp lệ trả về 401 Unauthorized."""
    with pytest.raises(HTTPException) as exc_info:
        require_customer(credentials=_make_bearer("invalid.jwt.token"), x_role=None, x_customer_id=None)
    assert exc_info.value.status_code == 401
    assert exc_info.value.detail["error"]["code"] == "UNAUTHORIZED"


def test_require_customer_rejects_jwt_with_non_customer_role():
    """JWT có role != customer bị chặn với mã 403 Forbidden."""
    token = _make_jwt({"sub": "4", "role": "admin"})
    with pytest.raises(HTTPException) as exc_info:
        require_customer(credentials=_make_bearer(token), x_role=None, x_customer_id=None)
    assert exc_info.value.status_code == 403


def test_require_customer_not_found_and_locked():
    """Khách hàng không tồn tại trả về 404; tài khoản bị khóa trả về 403."""
    with pytest.raises(HTTPException) as exc_not_found:
        require_customer(credentials=None, x_role="customer", x_customer_id=9999)
    assert exc_not_found.value.status_code == 404

    CUSTOMERS_DB[0]["status"] = "locked"
    with pytest.raises(HTTPException) as exc_locked:
        require_customer(credentials=None, x_role="customer", x_customer_id=4)
    assert exc_locked.value.status_code == 403


# ============================================================================
# 2. HỒ SƠ KHÁCH HÀNG (/customer/profile)
# ============================================================================


def test_get_customer_profile_success():
    """Lấy hồ sơ khách hàng kèm thống kê cắt tóc, chi tiêu, barber ruột và đánh giá."""
    c4 = require_customer(credentials=None, x_role="customer", x_customer_id=4)
    res = get_customer_profile(current_customer=c4)
    assert res["success"] is True

    data = res["data"]
    assert data["id"] == 4
    assert data["code"] == "USR-004"
    assert data["full_name"] == "Hoàng Gia Huy"
    assert data["tier"] == "VIP"
    assert data["stats"]["cut_count"] == 1
    assert data["stats"]["total_bookings"] == 4
    assert data["stats"]["total_spent"] == 250000
    assert data["stats"]["fav_barber"] == "Nguyễn Hoàng Nam"
    assert data["stats"]["reviews_sent"] == 1


def test_update_customer_profile_success():
    """Cập nhật họ tên, SĐT, avatar, ngày sinh, địa chỉ thành công."""
    c4 = require_customer(credentials=None, x_role="customer", x_customer_id=4)
    payload = CustomerProfileUpdateRequest(
        full_name="  Hoàng Gia Huy VIP  ",
        phone="0909.888.777",
        avatar="https://example.com/avatar-new.jpg",
        birthday="1994-12-20",
        address="  10 Đan Phượng, Hà Nội  ",
    )
    res = update_customer_profile(payload=payload, current_customer=c4)
    assert res["success"] is True
    data = res["data"]
    assert data["full_name"] == "Hoàng Gia Huy VIP"
    assert data["phone"] == "0909.888.777"
    assert data["avatar"] == "https://example.com/avatar-new.jpg"
    assert data["birthday"] == "1994-12-20"
    assert data["address"] == "10 Đan Phượng, Hà Nội"


def test_update_customer_profile_validation_errors():
    """Kiểm tra validate họ tên, SĐT không hợp lệ, SĐT trùng và ngày sinh sai định dạng."""
    c4 = require_customer(credentials=None, x_role="customer", x_customer_id=4)

    # Họ tên sau khi strip ngắn hơn 2 ký tự
    with pytest.raises(HTTPException) as exc_name:
        update_customer_profile(
            payload=CustomerProfileUpdateRequest(full_name=" A "),
            current_customer=c4,
        )
    assert exc_name.value.status_code == 400

    # Số điện thoại sai định dạng
    with pytest.raises(HTTPException) as exc_phone_fmt:
        update_customer_profile(
            payload=CustomerProfileUpdateRequest(phone="abc12345"),
            current_customer=c4,
        )
    assert exc_phone_fmt.value.status_code == 400

    # Số điện thoại trùng với khách hàng khác (khách hàng 5: 0978123456)
    with pytest.raises(HTTPException) as exc_phone_dup:
        update_customer_profile(
            payload=CustomerProfileUpdateRequest(phone="0978123456"),
            current_customer=c4,
        )
    assert exc_phone_dup.value.status_code == 400
    assert exc_phone_dup.value.detail["error"]["code"] == "PHONE_ALREADY_EXISTS"

    # Ngày sinh sai định dạng YYYY-MM-DD
    with pytest.raises(HTTPException) as exc_bday:
        update_customer_profile(
            payload=CustomerProfileUpdateRequest(birthday="15/08/1995"),
            current_customer=c4,
        )
    assert exc_bday.value.status_code == 400


# ============================================================================
# 3. LỊCH SỬ ĐẶT LỊCH (/customer/bookings)
# ============================================================================


def test_list_customer_bookings_and_filters():
    """Khách hàng chỉ thấy lịch hẹn của chính mình, hỗ trợ lọc status, search và phân trang."""
    c4 = require_customer(credentials=None, x_role="customer", x_customer_id=4)
    res_all = list_customer_bookings(
        status_filter=None, search=None, page=1, limit=10, current_customer=c4
    )
    assert res_all["success"] is True
    assert res_all["data"]["total"] == 4
    assert all(b["customer_id"] == 4 for b in res_all["data"]["items"])
    assert res_all["data"]["summary"] == {
        "total_bookings": 4,
        "upcoming": 2,
        "completed": 1,
        "cancelled": 1,
        "rejected": 0,
    }

    # Lọc trạng thái sắp tới (pending + confirmed)
    res_upcoming = list_customer_bookings(
        status_filter="upcoming", search=None, page=1, limit=10, current_customer=c4
    )
    assert res_upcoming["data"]["total"] == 2
    assert all(b["can_cancel"] is True for b in res_upcoming["data"]["items"])

    # Lọc theo từ khóa và phân trang
    res_search = list_customer_bookings(
        status_filter="all", search="Đế Vương", page=1, limit=10, current_customer=c4
    )
    assert res_search["data"]["total"] == 1
    assert res_search["data"]["items"][0]["id"] == 101
    assert res_search["data"]["items"][0]["can_cancel"] is False


def test_list_customer_bookings_invalid_status():
    """Trạng thái lọc không hợp lệ trả về 400."""
    c4 = require_customer(credentials=None, x_role="customer", x_customer_id=4)
    with pytest.raises(HTTPException) as exc_info:
        list_customer_bookings(
            status_filter="unknown_status", search=None, page=1, limit=10, current_customer=c4
        )
    assert exc_info.value.status_code == 400


def test_get_customer_booking_detail_permissions():
    """Xem chi tiết lịch hẹn của mình thành công; xem của người khác bị 403; không tồn tại bị 404."""
    c4 = require_customer(credentials=None, x_role="customer", x_customer_id=4)

    ok_res = get_customer_booking_detail(booking_id=101, current_customer=c4)
    assert ok_res["data"]["booking_code"] == "BK-2026-101"
    assert ok_res["data"]["can_cancel"] is False

    with pytest.raises(HTTPException) as exc_forbidden:
        get_customer_booking_detail(booking_id=102, current_customer=c4)
    assert exc_forbidden.value.status_code == 403

    with pytest.raises(HTTPException) as exc_not_found:
        get_customer_booking_detail(booking_id=99999, current_customer=c4)
    assert exc_not_found.value.status_code == 404


# ============================================================================
# 4. HÓA ĐƠN KHÁCH HÀNG (/customer/invoices)
# ============================================================================


def test_list_customer_invoices_and_filters():
    """Danh sách hóa đơn của khách hàng 4 kèm summary, lọc trạng thái/thanh toán và tìm kiếm."""
    c4 = require_customer(credentials=None, x_role="customer", x_customer_id=4)
    res = list_customer_invoices(
        payment_status=None,
        payment_method=None,
        search=None,
        page=1,
        limit=10,
        current_customer=c4,
    )
    assert res["success"] is True
    assert res["data"]["total"] == 2
    assert res["data"]["summary"]["total_spent"] == 250000
    assert res["data"]["summary"]["unpaid_amount"] == 405000

    res_paid = list_customer_invoices(
        payment_status="paid",
        payment_method="transfer",
        search="INV-2026-001",
        page=1,
        limit=10,
        current_customer=c4,
    )
    assert res_paid["data"]["total"] == 1
    assert res_paid["data"]["items"][0]["id"] == 1


def test_list_customer_invoices_invalid_filters():
    """Bộ lọc trạng thái hoặc phương thức thanh toán không hợp lệ trả về 400."""
    c4 = require_customer(credentials=None, x_role="customer", x_customer_id=4)

    with pytest.raises(HTTPException) as exc_status:
        list_customer_invoices(
            payment_status="wrong",
            payment_method=None,
            search=None,
            page=1,
            limit=10,
            current_customer=c4,
        )
    assert exc_status.value.status_code == 400

    with pytest.raises(HTTPException) as exc_method:
        list_customer_invoices(
            payment_status=None,
            payment_method="crypto",
            search=None,
            page=1,
            limit=10,
            current_customer=c4,
        )
    assert exc_method.value.status_code == 400


def test_get_customer_invoice_detail_permissions():
    """Xem chi tiết hóa đơn của mình thành công; của người khác bị 403; không có bị 404."""
    c4 = require_customer(credentials=None, x_role="customer", x_customer_id=4)

    ok_res = get_customer_invoice_detail(invoice_id=1, current_customer=c4)
    assert ok_res["data"]["invoice_code"] == "INV-2026-001"
    assert len(ok_res["data"]["items"]) == 2

    with pytest.raises(HTTPException) as exc_forbidden:
        get_customer_invoice_detail(invoice_id=2, current_customer=c4)
    assert exc_forbidden.value.status_code == 403

    with pytest.raises(HTTPException) as exc_not_found:
        get_customer_invoice_detail(invoice_id=99999, current_customer=c4)
    assert exc_not_found.value.status_code == 404


# ============================================================================
# 5. ĐÁNH GIÁ DỊCH VỤ (/customer/reviews)
# ============================================================================


def test_list_customer_reviews():
    """Danh sách đánh giá kèm điểm trung bình, phân bổ sao và lọc mine_only / rating."""
    c4 = require_customer(credentials=None, x_role="customer", x_customer_id=4)

    res_all = list_customer_reviews(
        rating=None, mine_only=False, page=1, limit=10, current_customer=c4
    )
    assert res_all["data"]["total"] == 2
    assert res_all["data"]["summary"]["average_rating"] == 5.0
    assert res_all["data"]["summary"]["breakdown"]["5"] == 2

    res_mine = list_customer_reviews(
        rating=5, mine_only=True, page=1, limit=10, current_customer=c4
    )
    assert res_mine["data"]["total"] == 1
    assert res_mine["data"]["items"][0]["customer_id"] == 4


def test_create_customer_review_for_completed_booking_and_general():
    """Gửi đánh giá mới cho lịch hẹn completed (verified=True) hoặc theo barber (verified=False)."""
    c4 = require_customer(credentials=None, x_role="customer", x_customer_id=4)

    # Thêm một lịch hẹn mới đã hoàn thành cho khách 4 để đánh giá
    CUSTOMER_BOOKINGS_DB.append(
        {
            "id": 199,
            "booking_code": "BK-2026-199",
            "customer_id": 4,
            "barber_id": 2,
            "barber_name": "Lê Minh Tuấn",
            "service_id": 3,
            "service_name": "Uốn Xoăn Hàn Quốc",
            "appointment_date": "2026-11-29T10:00:00",
            "date": "2026-11-29",
            "time": "10:00",
            "total_price": 450000,
            "status": "completed",
        }
    )

    verified_res = create_customer_review(
        payload=CustomerReviewCreateRequest(
            appointment_id=199,
            rating=5,
            comment="  Uốn tóc tự nhiên, giữ nếp rất lâu.  ",
        ),
        current_customer=c4,
    )
    assert verified_res["success"] is True
    assert verified_res["data"]["verified"] is True
    assert verified_res["data"]["barber_name"] == "Lê Minh Tuấn"
    assert verified_res["data"]["service_name"] == "Uốn Xoăn Hàn Quốc"

    # Đánh giá chung theo tên Barber (không gắn appointment_id)
    general_res = create_customer_review(
        payload=CustomerReviewCreateRequest(
            barber_name="Phạm Quốc Bảo",
            service_name="Cạo Râu Khăn Nóng",
            rating=4,
            comment="Dịch vụ chu đáo, không gian sạch sẽ.",
        ),
        current_customer=c4,
    )
    assert general_res["data"]["verified"] is False
    assert general_res["data"]["barber_name"] == "Phạm Quốc Bảo"


def test_create_customer_review_business_rules():
    """Kiểm tra các ràng buộc lỗi khi tạo đánh giá (trùng lịch, chưa hoàn thành, sai chủ, thiếu thông tin)."""
    c4 = require_customer(credentials=None, x_role="customer", x_customer_id=4)

    # Lịch hẹn 101 đã được đánh giá -> REVIEW_ALREADY_EXISTS (400)
    with pytest.raises(HTTPException) as exc_dup:
        create_customer_review(
            payload=CustomerReviewCreateRequest(
                appointment_id=101,
                rating=5,
                comment="Đánh giá lại lần 2",
            ),
            current_customer=c4,
        )
    assert exc_dup.value.status_code == 400
    assert exc_dup.value.detail["error"]["code"] == "REVIEW_ALREADY_EXISTS"

    # Lịch hẹn 103 đang confirmed (chưa completed) -> APPOINTMENT_NOT_COMPLETED (400)
    with pytest.raises(HTTPException) as exc_not_done:
        create_customer_review(
            payload=CustomerReviewCreateRequest(
                appointment_id=103,
                rating=5,
                comment="Chưa cắt xong đã đánh giá",
            ),
            current_customer=c4,
        )
    assert exc_not_done.value.status_code == 400
    assert exc_not_done.value.detail["error"]["code"] == "APPOINTMENT_NOT_COMPLETED"

    # Lịch hẹn 102 của khách 5 -> 403 FORBIDDEN
    with pytest.raises(HTTPException) as exc_forbidden:
        create_customer_review(
            payload=CustomerReviewCreateRequest(
                appointment_id=102,
                rating=5,
                comment="Đánh giá hộ người khác",
            ),
            current_customer=c4,
        )
    assert exc_forbidden.value.status_code == 403

    # Lịch hẹn không tồn tại -> 404 NOT_FOUND
    with pytest.raises(HTTPException) as exc_not_found:
        create_customer_review(
            payload=CustomerReviewCreateRequest(
                appointment_id=99999,
                rating=5,
                comment="Không có lịch hẹn này",
            ),
            current_customer=c4,
        )
    assert exc_not_found.value.status_code == 404

    # Thiếu cả appointment_id lẫn barber_id/barber_name -> 400 VALIDATION_ERROR
    with pytest.raises(HTTPException) as exc_missing:
        create_customer_review(
            payload=CustomerReviewCreateRequest(
                rating=5,
                comment="Thiếu thông tin thợ cắt",
            ),
            current_customer=c4,
        )
    assert exc_missing.value.status_code == 400

    # Comment chỉ toàn khoảng trắng -> 400 VALIDATION_ERROR
    with pytest.raises(HTTPException) as exc_blank_comment:
        create_customer_review(
            payload=CustomerReviewCreateRequest(
                barber_name="Nguyễn Hoàng Nam",
                rating=5,
                comment="     ",
            ),
            current_customer=c4,
        )
    assert exc_blank_comment.value.status_code == 400
