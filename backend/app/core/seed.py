"""Khởi tạo dữ liệu mẫu ban đầu vào MySQL (hoặc SQLite fallback) nếu các bảng còn trống."""
from datetime import datetime
import json

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.models.appointment import Appointment
from app.models.barber import Barber
from app.models.invoice import Invoice
from app.models.role import Role
from app.models.service import Service
from app.models.user import User


def ensure_roles(db: Session) -> dict[str, Role]:
    """Đảm bảo luôn có 3 vai trò chuẩn: admin, barber, customer."""
    existing = {r.role_name.lower(): r for r in db.query(Role).all()}
    defaults = [
        ("admin", "Quản trị viên hệ thống"),
        ("barber", "Thợ cắt tóc"),
        ("customer", "Khách hàng"),
    ]
    created = False
    for name, desc in defaults:
        if name not in existing:
            role = Role(role_name=name, description=desc)
            db.add(role)
            created = True
    if created:
        db.commit()
        existing = {r.role_name.lower(): r for r in db.query(Role).all()}
    return existing


def ensure_barber_accounts(db: Session, roles: dict[str, Role]) -> None:
    """Keep each barber profile linked to a barber login account and vice versa."""
    barber_role_id = roles["barber"].role_id
    barbers = db.query(Barber).all()
    linked_user_ids = {barber.user_id for barber in barbers if barber.user_id is not None}
    default_password_hash = None

    for barber in barbers:
        user = None
        if barber.user_id is not None:
            user = db.query(User).filter(
                User.user_id == barber.user_id,
                User.role_id == barber_role_id,
            ).first()

        if user is None:
            if barber.email:
                user = (
                    db.query(User)
                    .filter(
                        User.role_id == barber_role_id,
                        ~User.user_id.in_(linked_user_ids),
                        func.lower(User.email) == barber.email.strip().lower(),
                    )
                    .first()
                )
            if user is None and barber.phone:
                user = (
                    db.query(User)
                    .filter(
                        User.role_id == barber_role_id,
                        ~User.user_id.in_(linked_user_ids),
                        User.phone == barber.phone.strip(),
                        func.lower(User.full_name) == barber.full_name.strip().lower(),
                    )
                    .first()
                )

        if user is None:
            base_username = (barber.email or f"barber_{barber.barber_id}").split("@")[0].lower()
            base_username = "".join(
                char for char in base_username if char.isalnum() or char in ("_", ".")
            )[:60] or f"barber_{barber.barber_id}"
            username = base_username
            suffix = 1
            while db.query(User.user_id).filter(User.username == username).first():
                username = f"{base_username}_{suffix}"
                suffix += 1

            email = barber.email.strip().lower() if barber.email and barber.email.strip() else None
            if not email or db.query(User.user_id).filter(func.lower(User.email) == email).first():
                email = f"{username}@barberhub.vn"
                suffix = 1
                while db.query(User.user_id).filter(func.lower(User.email) == email).first():
                    email = f"{username}_{suffix}@barberhub.vn"
                    suffix += 1

            if default_password_hash is None:
                default_password_hash = hash_password("123456")
            user = User(
                username=username,
                password_hash=default_password_hash,
                full_name=barber.full_name,
                email=email,
                phone=barber.phone,
                role_id=barber_role_id,
                status="active",
            )
            db.add(user)
            db.flush()

        barber.user_id = user.user_id
        linked_user_ids.add(user.user_id)

    for user in db.query(User).filter(User.role_id == barber_role_id).all():
        if user.user_id not in linked_user_ids:
            db.add(
                Barber(
                    user_id=user.user_id,
                    full_name=user.full_name or user.username,
                    phone=user.phone,
                    email=user.email,
                    specialties="Tư vấn và tạo kiểu tóc",
                    experience=0,
                    rating=5.0,
                    completed_orders=0,
                    status="available",
                )
            )

    db.commit()


def seed_initial_data(db: Session) -> None:
    """Seed dữ liệu mẫu 1 lần duy nhất khi bảng đang trống (an toàn khi restart server)."""
    roles = ensure_roles(db)

    if db.query(User).count() == 0:
        default_pw = hash_password("123456")
        users = [
            User(
                username="admin",
                password_hash=default_pw,
                full_name="Trần Văn Thắng",
                email="admin@example.com",
                phone="0901234567",
                role_id=roles["admin"].role_id,
                status="active",
                created_at=datetime(2026, 9, 1, 9, 0),
            ),
            User(
                username="barber_nam",
                password_hash=default_pw,
                full_name="Nguyễn Hoàng Nam",
                email="nam.barber@barberhub.vn",
                phone="0912345678",
                role_id=roles["barber"].role_id,
                status="active",
                created_at=datetime(2026, 9, 5, 9, 0),
            ),
            User(
                username="barber_tuan",
                password_hash=default_pw,
                full_name="Lê Minh Tuấn",
                email="tuan.barber@barberhub.vn",
                phone="0923456789",
                role_id=roles["barber"].role_id,
                status="active",
                created_at=datetime(2026, 9, 10, 9, 0),
            ),
            User(
                username="customer_huy",
                password_hash=default_pw,
                full_name="Hoàng Gia Huy",
                email="customer@example.com",
                phone="0987654321",
                role_id=roles["customer"].role_id,
                status="active",
                created_at=datetime(2026, 10, 2, 9, 0),
            ),
            User(
                username="customer_vinh",
                password_hash=default_pw,
                full_name="Đặng Quang Vinh",
                email="quangvinh@gmail.com",
                phone="0978123456",
                role_id=roles["customer"].role_id,
                status="active",
                created_at=datetime(2026, 10, 8, 9, 0),
            ),
            User(
                username="customer_truong",
                password_hash=default_pw,
                full_name="Bùi Xuân Trường",
                email="xuantruong@gmail.com",
                phone="0945112233",
                role_id=roles["customer"].role_id,
                status="locked",
                created_at=datetime(2026, 10, 20, 9, 0),
            ),
        ]
        db.add_all(users)
        db.commit()

    if db.query(Service).count() == 0:
        services = [
            Service(
                name="Cắt Tóc Thương Gia",
                description="Tư vấn kiểu tóc phù hợp khuôn mặt, cắt tạo kiểu, gội xả thư giãn và vuốt sáp.",
                price=120000,
                duration=45,
                is_active=True,
            ),
            Service(
                name="Combo Đế Vương 7 Bước",
                description="Cắt tóc, cạo mặt khăn nóng, lột mụn cám, gội massage cổ vai gáy.",
                price=220000,
                duration=60,
                is_active=True,
            ),
            Service(
                name="Uốn Định Hình Hàn Quốc",
                description="Uốn tạo phồng tự nhiên giữ nếp 2-3 tháng bằng thuốc uốn cao cấp.",
                price=380000,
                duration=90,
                is_active=True,
            ),
            Service(
                name="Tẩy Tóc Bạch Kim Olaplex",
                description="Tẩy nâng tông kết hợp dưỡng phục hồi Olaplex giảm hư tổn tối đa.",
                price=550000,
                duration=120,
                is_active=False,
            ),
        ]
        db.add_all(services)
        db.commit()

    if db.query(Barber).count() == 0:
        barbers = [
            Barber(
                full_name="Nguyễn Hoàng Nam",
                phone="0912345678",
                email="nam.barber@barberhub.vn",
                specialties="Skin Fade & Pompadour cổ điển",
                experience=7,
                rating=4.9,
                completed_orders=148,
                shift="08:30 - 17:30",
                commission_rate=40,
                monthly_revenue=34500000,
                status="available",
                service_ids="1,2",
            ),
            Barber(
                full_name="Lê Minh Tuấn",
                phone="0923456789",
                email="tuan.barber@barberhub.vn",
                specialties="Uốn Layer & Nhuộm Hàn Quốc",
                experience=5,
                rating=4.8,
                completed_orders=132,
                shift="09:00 - 19:00",
                commission_rate=38,
                monthly_revenue=26800000,
                status="busy",
                service_ids="1,3",
            ),
            Barber(
                full_name="Phạm Quốc Bảo",
                phone="0934567890",
                email="bao.barber@barberhub.vn",
                specialties="Taper Fade & Cạo khăn nóng",
                experience=4,
                rating=4.7,
                completed_orders=115,
                shift="12:00 - 21:00",
                commission_rate=35,
                monthly_revenue=22400000,
                status="off",
                service_ids="1,2",
            ),
            Barber(
                full_name="Trần Đức Anh",
                phone="0945678901",
                email="ducanh.barber@barberhub.vn",
                specialties="Side Part & Mullet Hiện Đại",
                experience=4,
                rating=4.8,
                completed_orders=98,
                shift="08:30 - 17:30",
                commission_rate=35,
                monthly_revenue=19800000,
                status="available",
                service_ids="1,2,3",
            ),
            Barber(
                full_name="Vũ Hải Đăng",
                phone="0956789012",
                email="haidang.barber@barberhub.vn",
                specialties="Mohican & Uốn Premlock",
                experience=3,
                rating=4.6,
                completed_orders=76,
                shift="12:00 - 21:00",
                commission_rate=32,
                monthly_revenue=14500000,
                status="available",
                service_ids="1,3",
            ),
        ]
        db.add_all(barbers)
        db.commit()

    ensure_barber_accounts(db, roles)

    if db.query(Appointment).count() == 0:
        first_user = db.query(User).filter(User.email == "customer@example.com").first()
        barbers_by_name = {b.full_name: b for b in db.query(Barber).all()}
        services_by_name = {s.name: s for s in db.query(Service).all()}

        def _make_app(code, cname, cphone, bname, sname, dt, price, st, notes):
            return Appointment(
                code=code,
                customer_id=first_user.user_id if first_user else None,
                barber_id=barbers_by_name[bname].barber_id if bname in barbers_by_name else None,
                service_id=services_by_name[sname].service_id if sname in services_by_name else None,
                customer_name=cname,
                customer_phone=cphone,
                barber_name=bname,
                service_name=sname,
                appointment_date=dt,
                total_price=price,
                status=st,
                notes=notes,
            )

        apps = [
            _make_app("BK-2026-101", "Hoàng Gia Huy", "0987654321", "Nguyễn Hoàng Nam", "Combo Đế Vương 7 Bước", datetime(2026, 11, 14, 9, 30), 220000, "completed", "Khách quen, thích cắt fade cao"),
            _make_app("BK-2026-102", "Đặng Quang Vinh", "0978123456", "Lê Minh Tuấn", "Uốn Định Hình Hàn Quốc", datetime(2026, 11, 14, 10, 30), 380000, "confirmed", "Đặt trước qua website"),
            _make_app("BK-2026-103", "Vũ Đình Khoa", "0965432109", "Phạm Quốc Bảo", "Cắt Tóc Thương Gia", datetime(2026, 11, 14, 14, 0), 120000, "pending", "Chờ xác nhận khung giờ chiều"),
            _make_app("BK-2026-104", "Ngô Gia Bảo", "0977889900", "Trần Đức Anh", "Cắt Tóc Thương Gia", datetime(2026, 11, 13, 18, 0), 120000, "rejected", "Barber trùng lịch bảo trì ghế"),
            _make_app("BK-2026-105", "Bùi Xuân Trường", "0945112233", "Phạm Quốc Bảo", "Cạo Râu Khăn Nóng", datetime(2026, 11, 13, 16, 30), 80000, "cancelled", "Khách báo bận đột xuất"),
        ]
        db.add_all(apps)
        db.commit()

    if db.query(Invoice).count() == 0:
        invoices = [
            Invoice(
                invoice_code="INV-2026-001",
                appointment_code="BK-2026-101",
                customer_name="Hoàng Gia Huy",
                customer_phone="0987654321",
                barber_name="Nguyễn Hoàng Nam",
                created_at=datetime(2026, 11, 14, 10, 25),
                payment_method="transfer",
                payment_status="paid",
                subtotal=270000,
                discount=20000,
                total_amount=250000,
                notes="Thanh toán chuyển khoản VietQR",
                items_json=json.dumps(
                    [
                        {"service_name": "Combo Đế Vương 7 Bước", "quantity": 1, "unit_price": 220000},
                        {"service_name": "Sáp vuốt tóc Volcanic Clay", "quantity": 1, "unit_price": 50000},
                    ],
                    ensure_ascii=False,
                ),
            ),
            Invoice(
                invoice_code="INV-2026-002",
                appointment_code="BK-2026-102",
                customer_name="Đặng Quang Vinh",
                customer_phone="0978123456",
                barber_name="Lê Minh Tuấn",
                created_at=datetime(2026, 11, 14, 12, 10),
                payment_method="card",
                payment_status="paid",
                subtotal=500000,
                discount=50000,
                total_amount=450000,
                notes="Giảm 50.000đ ưu đãi combo Uốn + Cắt",
                items_json=json.dumps(
                    [
                        {"service_name": "Uốn Định Hình Hàn Quốc", "quantity": 1, "unit_price": 380000},
                        {"service_name": "Cắt Tóc Thương Gia", "quantity": 1, "unit_price": 120000},
                    ],
                    ensure_ascii=False,
                ),
            ),
            Invoice(
                invoice_code="INV-2026-003",
                appointment_code="BK-2026-103",
                customer_name="Vũ Đình Khoa",
                customer_phone="0965432109",
                barber_name="Phạm Quốc Bảo",
                created_at=datetime(2026, 11, 14, 14, 45),
                payment_method="cash",
                payment_status="unpaid",
                subtotal=200000,
                discount=0,
                total_amount=200000,
                notes="Khách chờ thanh toán tại quầy",
                items_json=json.dumps(
                    [
                        {"service_name": "Cắt Tóc Thương Gia", "quantity": 1, "unit_price": 120000},
                        {"service_name": "Cạo Râu Khăn Nóng", "quantity": 1, "unit_price": 80000},
                    ],
                    ensure_ascii=False,
                ),
            ),
            Invoice(
                invoice_code="INV-2026-004",
                appointment_code="BK-2026-092",
                customer_name="Lương Thế Thành",
                customer_phone="0918273645",
                barber_name="Nguyễn Hoàng Nam",
                created_at=datetime(2026, 11, 12, 19, 5),
                payment_method="transfer",
                payment_status="refunded",
                subtotal=380000,
                discount=0,
                total_amount=380000,
                notes="Hoàn tiền cọc do khách dời lịch",
                items_json=json.dumps(
                    [{"service_name": "Uốn Định Hình Hàn Quốc", "quantity": 1, "unit_price": 380000}],
                    ensure_ascii=False,
                ),
            ),
        ]
        db.add_all(invoices)
        db.commit()
