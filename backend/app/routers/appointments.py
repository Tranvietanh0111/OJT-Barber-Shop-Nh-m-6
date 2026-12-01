"""Router `appointments` – API Đặt lịch công khai & tra cứu lịch hẹn (lưu MySQL bảng `appointments`)."""
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.appointment import Appointment
from app.routers.admin_appointments import create_appointment_record, serialize_appointment
from app.utils.response import error, success

router = APIRouter(prefix="/appointments", tags=["Đặt lịch hẹn (Appointments)"])


class PublicBookingRequest(BaseModel):
    customer_name: str = Field(..., min_length=2, max_length=100)
    customer_phone: str = Field(..., min_length=8, max_length=20)
    barber_name: str = Field(..., min_length=2, max_length=100)
    service_name: str = Field(..., min_length=2, max_length=150)
    date: str = Field(..., description="YYYY-MM-DD")
    time: str = Field(..., description="HH:MM")
    price: int = Field(default=0, ge=0)
    notes: Optional[str] = Field(default="")


@router.get("")
def list_public_appointments(
    phone: Optional[str] = Query(default=None, description="Tra cứu lịch hẹn theo SĐT khách hàng"),
    code: Optional[str] = Query(default=None, description="Tra cứu theo mã lịch hẹn #BK-..."),
    barber_name: Optional[str] = Query(default=None, description="Lọc theo tên Barber"),
    date: Optional[str] = Query(default=None, description="Lọc theo ngày (YYYY-MM-DD)"),
    db: Session = Depends(get_db),
):
    """Lấy danh sách / tra cứu lịch hẹn từ MySQL."""
    items = [
        serialize_appointment(a)
        for a in db.query(Appointment).order_by(Appointment.appointment_id.desc()).all()
    ]
    if phone:
        kw = phone.strip()
        items = [a for a in items if kw in a["customer_phone"]]
    if code:
        kw = code.strip().lower()
        items = [a for a in items if kw in a["code"].lower()]
    if barber_name:
        items = [a for a in items if a["barber_name"].lower() == barber_name.strip().lower()]
    if date:
        items = [a for a in items if a["date"] == date.strip()]

    return success(data={"items": items, "total": len(items)}, message="Lấy danh sách lịch hẹn thành công")


@router.get("/lookup")
def lookup_public_appointments(
    query: str = Query(..., min_length=3, description="Mã lịch hoặc số điện thoại chính xác"),
    db: Session = Depends(get_db),
):
    """Khách vãng lai tra cứu lịch bằng mã lịch hoặc số điện thoại chính xác."""
    lookup = query.strip()
    if not lookup:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=error("VALIDATION_ERROR", "Nhập mã lịch hoặc số điện thoại để tra cứu."),
        )
    if lookup.startswith("#"):
        lookup = lookup[1:]
    if lookup.lower().startswith("bk-"):
        query_filter = func.lower(Appointment.code) == lookup.lower()
    else:
        query_filter = Appointment.customer_phone == lookup

    appointments = (
        db.query(Appointment)
        .filter(query_filter)
        .order_by(Appointment.appointment_date.desc())
        .all()
    )
    items = [serialize_appointment(item) for item in appointments]
    return success(data={"items": items, "total": len(items)}, message="Tra cứu lịch hẹn thành công")


@router.post("", status_code=status.HTTP_201_CREATED)
def create_public_booking(payload: PublicBookingRequest, db: Session = Depends(get_db)):
    """Khách vãng lai hoặc khách hàng đặt lịch hẹn mới và lưu vào MySQL."""
    created = create_appointment_record(
        db,
        customer_name=payload.customer_name,
        customer_phone=payload.customer_phone,
        barber_name=payload.barber_name,
        service_name=payload.service_name,
        date_str=payload.date,
        time_str=payload.time,
        price=payload.price,
        status_val="pending",
        notes=payload.notes or "Đặt lịch trực tuyến",
    )
    return success(data=serialize_appointment(created), message="Đặt lịch hẹn thành công")


@router.get("/{appointment_id}")
def get_public_appointment(appointment_id: int, db: Session = Depends(get_db)):
    """Xem chi tiết một lịch hẹn theo ID."""
    item = db.query(Appointment).filter(Appointment.appointment_id == appointment_id).first()
    if not item:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=error("APPOINTMENT_NOT_FOUND", f"Không tìm thấy lịch hẹn có ID={appointment_id}"),
        )
    return success(data=serialize_appointment(item), message="Lấy chi tiết lịch hẹn thành công")


@router.patch("/{appointment_id}/cancel")
def cancel_public_appointment(
    appointment_id: int,
    phone: str = Query(..., min_length=8),
    code: str = Query(..., min_length=3),
    db: Session = Depends(get_db),
):
    """Hủy lịch hẹn trong MySQL khi còn ở trạng thái pending hoặc confirmed."""
    item = db.query(Appointment).filter(Appointment.appointment_id == appointment_id).first()
    if not item:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=error("APPOINTMENT_NOT_FOUND", f"Không tìm thấy lịch hẹn có ID={appointment_id}"),
        )
    if item.code != code.strip() or item.customer_phone != phone.strip():
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=error("FORBIDDEN", "Mã lịch hoặc số điện thoại không khớp."),
        )
    if (item.status or "").lower() in ("completed", "cancelled"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=error("CANNOT_CANCEL", "Không thể hủy lịch hẹn đã hoàn thành hoặc đã hủy."),
        )
    item.status = "cancelled"
    db.commit()
    db.refresh(item)
    return success(data=serialize_appointment(item), message="Đã hủy lịch hẹn thành công")
