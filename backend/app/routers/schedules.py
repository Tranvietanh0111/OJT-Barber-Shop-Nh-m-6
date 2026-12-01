"""Router `schedules` – Lịch làm việc Barber & kiểm tra khung giờ trống (/api/v1/schedules)."""
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Query

from app.routers import admin_appointments, admin_barbers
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
):
    """Lấy danh sách ca làm việc của đội ngũ Barber kèm tình trạng sẵn sàng."""
    items: List[Dict[str, Any]] = []
    for b in admin_barbers.BARBERS_DB:
        if barber_name and b["full_name"].lower() != barber_name.strip().lower():
            continue
        booked = [
            a["time"]
            for a in admin_appointments.APPOINTMENTS_DB
            if a["barber_name"].lower() == b["full_name"].lower()
            and (not date or a["date"] == date.strip())
            and a["status"] not in ("cancelled", "rejected")
        ]
        items.append(
            {
                "barber_id": b["id"],
                "code": b["code"],
                "barber_name": b["full_name"],
                "specialty": b["specialty"],
                "shift": b["shift"],
                "status": b["status"],
                "booked_slots": booked,
                "available_slots": [s for s in DEFAULT_SLOTS if s not in booked],
            }
        )
    return success(data={"items": items, "total": len(items)}, message="Lấy lịch làm việc Barber thành công")


@router.get("/available-slots")
def get_available_slots(
    barber_name: str = Query(..., description="Tên Barber cần kiểm tra"),
    date: str = Query(..., description="Ngày đặt lịch (YYYY-MM-DD)"),
):
    """Trả về danh sách các khung giờ trống và đã đặt của 1 Barber theo ngày."""
    booked = {
        a["time"]
        for a in admin_appointments.APPOINTMENTS_DB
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
