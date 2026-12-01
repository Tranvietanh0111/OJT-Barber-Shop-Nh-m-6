"""Router `schedules` – Lịch làm việc Barber & kiểm tra khung giờ trống từ MySQL (/api/v1/schedules)."""
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.appointment import Appointment
from app.models.barber import Barber
from app.routers.admin_appointments import serialize_appointment
from app.utils.response import success

router = APIRouter(prefix="/schedules", tags=["Lịch làm việc & Khung giờ (Schedules)"])

DEFAULT_SLOTS = [
    "08:30", "09:00", "09:30", "10:00", "10:30", "11:00",
    "13:30", "14:00", "14:30", "15:00", "15:30", "16:00",
    "16:30", "17:00", "18:00", "19:00", "20:00",
]


@router.get("")
def list_schedules(
    barber_name: Optional[str] = Query(default=None, description="Lọc theo tên Barber"),
    date: Optional[str] = Query(default=None, description="Ngày kiểm tra (YYYY-MM-DD)"),
    db: Session = Depends(get_db),
):
    """Lấy danh sách ca làm việc của đội ngũ Barber kèm tình trạng trống/đã đặt từ MySQL."""
    barbers = db.query(Barber).order_by(Barber.barber_id.asc()).all()
    apps = [serialize_appointment(a) for a in db.query(Appointment).all()]

    items: List[Dict[str, Any]] = []
    for b in barbers:
        if barber_name and b.full_name.lower() != barber_name.strip().lower():
            continue
        booked = [
            a["time"]
            for a in apps
            if a["barber_name"].lower() == b.full_name.lower()
            and (not date or a["date"] == date.strip())
            and a["status"] not in ("cancelled", "rejected")
        ]
        items.append(
            {
                "barber_id": b.barber_id,
                "code": f"BB-{b.barber_id:02d}",
                "barber_name": b.full_name,
                "specialty": b.specialties or "",
                "shift": b.shift or "08:30 - 17:30",
                "status": (b.status or "available").lower(),
                "booked_slots": booked,
                "available_slots": [s for s in DEFAULT_SLOTS if s not in booked],
            }
        )
    return success(data={"items": items, "total": len(items)}, message="Lấy lịch làm việc Barber thành công")


@router.get("/available-slots")
def get_available_slots(
    barber_name: str = Query(..., description="Tên Barber cần kiểm tra"),
    date: str = Query(..., description="Ngày đặt lịch (YYYY-MM-DD)"),
    db: Session = Depends(get_db),
):
    """Trả về danh sách các khung giờ trống và đã đặt của 1 Barber theo ngày từ MySQL."""
    apps = [serialize_appointment(a) for a in db.query(Appointment).all()]
    booked = {
        a["time"]
        for a in apps
        if a["barber_name"].lower() == barber_name.strip().lower()
        and a["date"] == date.strip()
        and a["status"] not in ("cancelled", "rejected")
    }
    slots = [{"time": t, "available": t not in booked} for t in DEFAULT_SLOTS]
    return success(
        data={
            "barber_name": barber_name,
            "date": date,
            "slots": slots,
            "available_count": sum(1 for s in slots if s["available"]),
        },
        message="Lấy khung giờ trống thành công",
    )
