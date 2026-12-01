"""Router `appointments` – API Đặt lịch công khai & tra cứu lịch hẹn (/api/v1/appointments)."""
from copy import deepcopy
from typing import Optional

from fastapi import APIRouter, HTTPException, Query, status
from pydantic import BaseModel, Field

from app.routers import admin_appointments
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
):
    """Lấy danh sách / tra cứu lịch hẹn (đồng bộ trực tiếp với Admin Appointments)."""
    items = deepcopy(admin_appointments.APPOINTMENTS_DB)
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


@router.post("", status_code=status.HTTP_201_CREATED)
def create_public_booking(payload: PublicBookingRequest):
    """Khách vãng lai hoặc khách hàng đặt lịch hẹn mới (tự kiểm tra trùng khung giờ Barber)."""
    for existing in admin_appointments.APPOINTMENTS_DB:
        if (
            existing["barber_name"].strip().lower() == payload.barber_name.strip().lower()
            and existing["date"] == payload.date.strip()
            and existing["time"] == payload.time.strip()
            and existing["status"] not in ("cancelled", "rejected")
        ):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=error("SLOT_CONFLICT", "Barber đã có khách đặt khung giờ này. Vui lòng chọn giờ khác."),
            )

    next_id = max((a["id"] for a in admin_appointments.APPOINTMENTS_DB), default=0) + 1
    new_item = {
        "id": next_id,
        "code": f"BK-2026-{100 + next_id}",
        "customer_name": payload.customer_name.strip(),
        "customer_phone": payload.customer_phone.strip(),
        "barber_name": payload.barber_name.strip(),
        "service_name": payload.service_name.strip(),
        "date": payload.date.strip(),
        "time": payload.time.strip(),
        "price": payload.price,
        "status": "pending",
        "notes": (payload.notes or "Đặt lịch trực tuyến").strip(),
    }
    admin_appointments.APPOINTMENTS_DB.insert(0, new_item)
    return success(data=new_item, message="Đặt lịch hẹn thành công")


@router.get("/{appointment_id}")
def get_public_appointment(appointment_id: int):
    """Xem chi tiết một lịch hẹn theo ID."""
    for item in admin_appointments.APPOINTMENTS_DB:
        if item["id"] == appointment_id:
            return success(data=item, message="Lấy chi tiết lịch hẹn thành công")
    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail=error("APPOINTMENT_NOT_FOUND", f"Không tìm thấy lịch hẹn có ID={appointment_id}"),
    )


@router.patch("/{appointment_id}/cancel")
def cancel_public_appointment(appointment_id: int):
    """Hủy lịch hẹn khi còn ở trạng thái pending hoặc confirmed."""
    for item in admin_appointments.APPOINTMENTS_DB:
        if item["id"] == appointment_id:
            if item["status"] in ("completed", "cancelled"):
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=error("CANNOT_CANCEL", "Không thể hủy lịch hẹn đã hoàn thành hoặc đã hủy."),
                )
            item["status"] = "cancelled"
            return success(data=item, message="Đã hủy lịch hẹn thành công")
    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail=error("APPOINTMENT_NOT_FOUND", f"Không tìm thấy lịch hẹn có ID={appointment_id}"),
    )
