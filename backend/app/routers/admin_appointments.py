"""5. API Quản lý lịch hẹn (Admin Appointment Management API – lưu MySQL qua SQLAlchemy) – Phụ trách: Trần Văn Thắng."""
from datetime import datetime
from typing import Any, Dict, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.appointment import Appointment
from app.models.barber import Barber
from app.models.service import Service
from app.models.user import User
from app.routers.admin_users import require_admin
from app.utils.response import error, success

router = APIRouter(tags=["Admin - 5. Quản lý lịch hẹn"])

VALID_APPOINTMENT_STATUSES = {"pending", "confirmed", "completed", "rejected", "cancelled"}


class AppointmentCreateRequest(BaseModel):
    customer_name: str = Field(..., min_length=2, max_length=100, description="Họ tên khách hàng")
    customer_phone: str = Field(..., min_length=8, max_length=20, description="Số điện thoại khách hàng")
    barber_name: str = Field(..., min_length=2, max_length=100, description="Tên Barber phụ trách")
    service_name: str = Field(..., min_length=2, max_length=150, description="Tên dịch vụ")
    date: str = Field(..., description="Ngày hẹn (YYYY-MM-DD)")
    time: str = Field(..., description="Giờ hẹn (HH:MM)")
    price: int = Field(default=0, ge=0, description="Giá dịch vụ dự kiến (VNĐ)")
    status: str = Field(default="pending", description="pending | confirmed | completed | rejected | cancelled")
    notes: Optional[str] = Field(default="", description="Ghi chú thêm")


class AppointmentUpdateRequest(BaseModel):
    customer_name: Optional[str] = Field(default=None, min_length=2, max_length=100)
    customer_phone: Optional[str] = Field(default=None, min_length=8, max_length=20)
    barber_name: Optional[str] = Field(default=None, min_length=2, max_length=100)
    service_name: Optional[str] = Field(default=None, min_length=2, max_length=150)
    date: Optional[str] = None
    time: Optional[str] = None
    price: Optional[int] = Field(default=None, ge=0)
    status: Optional[str] = None
    notes: Optional[str] = None


class AppointmentStatusPatchRequest(BaseModel):
    status: str = Field(..., description="pending | confirmed | completed | rejected | cancelled")


def parse_appointment_datetime(date_str: str, time_str: str) -> datetime:
    try:
        return datetime.strptime(f"{date_str.strip()} {time_str.strip()}", "%Y-%m-%d %H:%M")
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=error("INVALID_DATETIME", "Định dạng ngày/giờ phải là YYYY-MM-DD và HH:MM."),
        )


def serialize_appointment(app_item: Appointment) -> Dict[str, Any]:
    dt = app_item.appointment_date or datetime.now()
    return {
        "id": app_item.appointment_id,
        "code": app_item.code or f"BK-2026-{100 + app_item.appointment_id}",
        "customer_name": app_item.customer_name or (app_item.customer.full_name if app_item.customer else "Khách hàng"),
        "customer_phone": app_item.customer_phone or (app_item.customer.phone if app_item.customer else ""),
        "barber_name": app_item.barber_name or (app_item.barber.full_name if app_item.barber else ""),
        "service_name": app_item.service_name or (app_item.service.name if app_item.service else ""),
        "date": dt.strftime("%Y-%m-%d"),
        "time": dt.strftime("%H:%M"),
        "price": int(round(float(app_item.total_price or 0))),
        "status": (app_item.status or "pending").lower(),
        "notes": app_item.notes or "",
    }


def check_slot_conflict(
    db: Session,
    barber_name: str,
    dt: datetime,
    exclude_id: Optional[int] = None,
) -> bool:
    query = db.query(Appointment).filter(
        func.lower(Appointment.barber_name) == barber_name.strip().lower(),
        Appointment.appointment_date == dt,
        func.lower(Appointment.status).notin_(["cancelled", "rejected"]),
    )
    if exclude_id is not None:
        query = query.filter(Appointment.appointment_id != exclude_id)
    return query.first() is not None


def create_appointment_record(
    db: Session,
    *,
    customer_name: str,
    customer_phone: str,
    barber_name: str,
    service_name: str,
    date_str: str,
    time_str: str,
    price: int,
    status_val: str = "pending",
    notes: str = "",
) -> Appointment:
    dt = parse_appointment_datetime(date_str, time_str)
    if check_slot_conflict(db, barber_name, dt):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=error("SLOT_CONFLICT", "Barber đã có lịch hẹn vào khung giờ này."),
        )

    barber = db.query(Barber).filter(func.lower(Barber.full_name) == barber_name.strip().lower()).first()
    service = db.query(Service).filter(func.lower(Service.name) == service_name.strip().lower()).first()
    customer = db.query(User).filter(User.phone == customer_phone.strip()).first()

    item = Appointment(
        customer_id=customer.user_id if customer else None,
        barber_id=barber.barber_id if barber else None,
        service_id=service.service_id if service else None,
        customer_name=customer_name.strip(),
        customer_phone=customer_phone.strip(),
        barber_name=barber_name.strip(),
        service_name=service_name.strip(),
        appointment_date=dt,
        total_price=price,
        status=status_val,
        notes=(notes or "").strip(),
    )
    db.add(item)
    db.flush()
    item.code = f"BK-2026-{100 + item.appointment_id}"
    db.commit()
    db.refresh(item)
    return item


@router.get("/appointments")
def list_appointments(
    search: Optional[str] = Query(default=None, description="Tìm theo mã lịch, tên khách, SĐT, Barber hoặc dịch vụ"),
    status_filter: Optional[str] = Query(default=None, alias="status", description="Lọc theo trạng thái"),
    barber: Optional[str] = Query(default=None, description="Lọc theo tên Barber"),
    date: Optional[str] = Query(default=None, description="Lọc theo ngày hẹn (YYYY-MM-DD)"),
    db: Session = Depends(get_db),
    _: Dict[str, Any] = Depends(require_admin),
):
    """Lấy danh sách lịch hẹn từ MySQL kèm bộ lọc và thống kê trạng thái."""
    all_apps = [
        serialize_appointment(a)
        for a in db.query(Appointment).order_by(Appointment.appointment_id.desc()).all()
    ]
    items = list(all_apps)

    if search:
        kw = search.strip().lower()
        items = [
            a for a in items
            if kw in a["code"].lower()
            or kw in a["customer_name"].lower()
            or kw in a["customer_phone"].lower()
            or kw in a["barber_name"].lower()
            or kw in a["service_name"].lower()
        ]

    if status_filter and status_filter.lower() != "all":
        items = [a for a in items if a["status"] == status_filter.lower()]

    if barber and barber.lower() != "all":
        items = [a for a in items if a["barber_name"].lower() == barber.strip().lower()]

    if date:
        items = [a for a in items if a["date"] == date.strip()]

    summary = {
        "total": len(all_apps),
        "pending": len([a for a in all_apps if a["status"] == "pending"]),
        "confirmed": len([a for a in all_apps if a["status"] == "confirmed"]),
        "completed": len([a for a in all_apps if a["status"] == "completed"]),
        "rejected": len([a for a in all_apps if a["status"] == "rejected"]),
        "cancelled": len([a for a in all_apps if a["status"] == "cancelled"]),
    }

    return success(
        data={"items": items, "total": len(items), "summary": summary},
        message="Lấy danh sách lịch hẹn thành công",
    )


@router.get("/appointments/{appointment_id}")
def get_appointment_detail(
    appointment_id: int,
    db: Session = Depends(get_db),
    _: Dict[str, Any] = Depends(require_admin),
):
    """Lấy chi tiết một lịch hẹn theo ID."""
    app_item = db.query(Appointment).filter(Appointment.appointment_id == appointment_id).first()
    if not app_item:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=error("APPOINTMENT_NOT_FOUND", f"Không tìm thấy lịch hẹn có ID={appointment_id}"),
        )
    return success(data=serialize_appointment(app_item), message="Lấy chi tiết lịch hẹn thành công")


@router.post("/appointments", status_code=status.HTTP_201_CREATED)
def create_appointment(
    payload: AppointmentCreateRequest,
    db: Session = Depends(get_db),
    _: Dict[str, Any] = Depends(require_admin),
):
    """Tạo lịch hẹn mới và lưu vào bảng `appointments` trong MySQL."""
    st = payload.status.strip().lower()
    if st not in VALID_APPOINTMENT_STATUSES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=error(
                "INVALID_STATUS",
                f"Trạng thái lịch hẹn chỉ nhận: {', '.join(sorted(VALID_APPOINTMENT_STATUSES))}",
            ),
        )
    created = create_appointment_record(
        db,
        customer_name=payload.customer_name,
        customer_phone=payload.customer_phone,
        barber_name=payload.barber_name,
        service_name=payload.service_name,
        date_str=payload.date,
        time_str=payload.time,
        price=payload.price,
        status_val=st,
        notes=payload.notes or "",
    )
    return success(data=serialize_appointment(created), message="Tạo lịch hẹn mới thành công")


@router.put("/appointments/{appointment_id}")
def update_appointment(
    appointment_id: int,
    payload: AppointmentUpdateRequest,
    db: Session = Depends(get_db),
    _: Dict[str, Any] = Depends(require_admin),
):
    """Cập nhật thông tin lịch hẹn trong MySQL."""
    app_item = db.query(Appointment).filter(Appointment.appointment_id == appointment_id).first()
    if not app_item:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=error("APPOINTMENT_NOT_FOUND", f"Không tìm thấy lịch hẹn có ID={appointment_id}"),
        )

    if payload.status is not None:
        st = payload.status.strip().lower()
        if st not in VALID_APPOINTMENT_STATUSES:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=error("INVALID_STATUS", "Trạng thái lịch hẹn không hợp lệ."),
            )
        app_item.status = st

    if payload.customer_name is not None:
        app_item.customer_name = payload.customer_name.strip()
    if payload.customer_phone is not None:
        app_item.customer_phone = payload.customer_phone.strip()
    if payload.barber_name is not None:
        app_item.barber_name = payload.barber_name.strip()
    if payload.service_name is not None:
        app_item.service_name = payload.service_name.strip()
    if payload.price is not None:
        app_item.total_price = payload.price
    if payload.notes is not None:
        app_item.notes = payload.notes.strip()

    if payload.date is not None or payload.time is not None:
        cur = app_item.appointment_date or datetime.now()
        next_date = payload.date.strip() if payload.date else cur.strftime("%Y-%m-%d")
        next_time = payload.time.strip() if payload.time else cur.strftime("%H:%M")
        app_item.appointment_date = parse_appointment_datetime(next_date, next_time)

    db.commit()
    db.refresh(app_item)
    return success(data=serialize_appointment(app_item), message="Cập nhật lịch hẹn thành công")


@router.patch("/appointments/{appointment_id}/status")
def update_appointment_status(
    appointment_id: int,
    payload: AppointmentStatusPatchRequest,
    db: Session = Depends(get_db),
    _: Dict[str, Any] = Depends(require_admin),
):
    """Cập nhật nhanh trạng thái lịch hẹn."""
    st = payload.status.strip().lower()
    if st not in VALID_APPOINTMENT_STATUSES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=error(
                "INVALID_STATUS",
                f"Trạng thái lịch hẹn chỉ nhận: {', '.join(sorted(VALID_APPOINTMENT_STATUSES))}",
            ),
        )
    app_item = db.query(Appointment).filter(Appointment.appointment_id == appointment_id).first()
    if not app_item:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=error("APPOINTMENT_NOT_FOUND", f"Không tìm thấy lịch hẹn có ID={appointment_id}"),
        )
    app_item.status = st
    db.commit()
    db.refresh(app_item)
    return success(data=serialize_appointment(app_item), message="Cập nhật trạng thái lịch hẹn thành công")


@router.delete("/appointments/{appointment_id}")
def delete_appointment(
    appointment_id: int,
    db: Session = Depends(get_db),
    _: Dict[str, Any] = Depends(require_admin),
):
    """Xóa lịch hẹn khỏi MySQL theo ID."""
    app_item = db.query(Appointment).filter(Appointment.appointment_id == appointment_id).first()
    if not app_item:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=error("APPOINTMENT_NOT_FOUND", f"Không tìm thấy lịch hẹn có ID={appointment_id}"),
        )
    deleted_data = serialize_appointment(app_item)
    db.delete(app_item)
    db.commit()
    return success(data=deleted_data, message="Xóa lịch hẹn thành công")
