"""2. API Quản lý Barber (Barber Management CRUD API – lưu MySQL qua SQLAlchemy) – Phụ trách: Trần Văn Thắng."""
from typing import Any, Dict, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.barber import Barber
from app.routers.admin_users import require_admin
from app.utils.response import error, success

router = APIRouter(tags=["Admin - 2. Quản lý Barber"])

VALID_BARBER_STATUSES = {"available", "busy", "off", "inactive"}


class BarberCreateRequest(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=100, description="Họ và tên Barber")
    phone: str = Field(..., min_length=8, max_length=20, description="Số điện thoại")
    email: Optional[str] = Field(default=None, description="Email liên hệ")
    specialty: str = Field(..., min_length=2, max_length=150, description="Chuyên môn chính")
    experience_years: int = Field(default=1, ge=0, le=50, description="Số năm kinh nghiệm")
    shift: str = Field(default="08:30 - 17:30", description="Ca làm việc")
    commission_rate: int = Field(default=35, ge=0, le=100, description="Tỷ lệ hoa hồng (%)")
    status: str = Field(default="available", description="available | busy | off | inactive")


class BarberUpdateRequest(BaseModel):
    full_name: Optional[str] = Field(default=None, min_length=2, max_length=100)
    phone: Optional[str] = Field(default=None, min_length=8, max_length=20)
    email: Optional[str] = None
    specialty: Optional[str] = None
    experience_years: Optional[int] = Field(default=None, ge=0, le=50)
    shift: Optional[str] = None
    commission_rate: Optional[int] = Field(default=None, ge=0, le=100)
    status: Optional[str] = None


class BarberStatusPatchRequest(BaseModel):
    status: str = Field(..., description="available | busy | off | inactive")


def serialize_barber(barber: Barber) -> Dict[str, Any]:
    return {
        "id": barber.barber_id,
        "code": f"BB-{barber.barber_id:02d}",
        "full_name": barber.full_name,
        "phone": barber.phone or "",
        "email": barber.email or f"barber{barber.barber_id}@barberhub.vn",
        "specialty": barber.specialties or "",
        "experience_years": barber.experience or 0,
        "rating": round(float(barber.rating if barber.rating is not None else 5.0), 1),
        "completed_orders": barber.completed_orders or 0,
        "shift": barber.shift or "08:30 - 17:30",
        "commission_rate": barber.commission_rate if barber.commission_rate is not None else 35,
        "monthly_revenue": barber.monthly_revenue or 0,
        "status": (barber.status or "available").lower(),
    }


@router.get("/barbers")
def list_barbers(
    search: Optional[str] = Query(default=None, description="Tìm kiếm theo tên, mã BB, SĐT hoặc chuyên môn"),
    status_filter: Optional[str] = Query(default=None, alias="status", description="available | busy | off | inactive"),
    page: int = Query(default=1, ge=1, description="Trang hiện tại"),
    limit: int = Query(default=20, ge=1, le=100, description="Số bản ghi mỗi trang"),
    db: Session = Depends(get_db),
    _: Dict[str, Any] = Depends(require_admin),
):
    """Lấy danh sách Barber từ MySQL kèm tìm kiếm, lọc trạng thái và phân trang."""
    all_barbers = [serialize_barber(b) for b in db.query(Barber).order_by(Barber.barber_id.asc()).all()]
    items = list(all_barbers)

    if search:
        kw = search.strip().lower()
        items = [
            b for b in items
            if kw in b["full_name"].lower()
            or kw in b["specialty"].lower()
            or kw in b["phone"].lower()
            or kw in b["code"].lower()
        ]

    if status_filter and status_filter.lower() != "all":
        items = [b for b in items if b["status"] == status_filter.lower()]

    total = len(items)
    start = (page - 1) * limit
    paginated_items = items[start : start + limit]

    summary = {
        "total_barbers": len(all_barbers),
        "available": len([b for b in all_barbers if b["status"] == "available"]),
        "busy": len([b for b in all_barbers if b["status"] == "busy"]),
        "off": len([b for b in all_barbers if b["status"] == "off"]),
        "inactive": len([b for b in all_barbers if b["status"] == "inactive"]),
    }

    return success(
        data={
            "items": paginated_items,
            "total": total,
            "page": page,
            "limit": limit,
            "summary": summary,
        },
        message="Lấy danh sách Barber thành công",
    )


@router.get("/barbers/{barber_id}")
def get_barber_detail(
    barber_id: int,
    db: Session = Depends(get_db),
    _: Dict[str, Any] = Depends(require_admin),
):
    """Xem thông tin chi tiết một Barber theo ID."""
    barber = db.query(Barber).filter(Barber.barber_id == barber_id).first()
    if not barber:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=error("BARBER_NOT_FOUND", f"Không tìm thấy Barber có ID={barber_id}"),
        )
    return success(data=serialize_barber(barber), message="Lấy chi tiết Barber thành công")


@router.post("/barbers", status_code=status.HTTP_201_CREATED)
def create_barber(
    payload: BarberCreateRequest,
    db: Session = Depends(get_db),
    _: Dict[str, Any] = Depends(require_admin),
):
    """Thêm mới Barber vào bảng `barbers` trong MySQL."""
    st = payload.status.strip().lower()
    if st not in VALID_BARBER_STATUSES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=error("INVALID_STATUS", f"Trạng thái Barber chỉ nhận: {', '.join(sorted(VALID_BARBER_STATUSES))}"),
        )

    clean_phone = payload.phone.strip()
    if db.query(Barber).filter(Barber.phone == clean_phone).first():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=error("PHONE_ALREADY_EXISTS", "Số điện thoại của Barber đã tồn tại trong hệ thống."),
        )

    barber = Barber(
        full_name=payload.full_name.strip(),
        phone=clean_phone,
        email=payload.email.strip() if payload.email else None,
        specialties=payload.specialty.strip(),
        experience=payload.experience_years,
        rating=5.0,
        completed_orders=0,
        shift=payload.shift.strip(),
        commission_rate=payload.commission_rate,
        monthly_revenue=0,
        status=st,
    )
    db.add(barber)
    db.commit()
    db.refresh(barber)
    return success(data=serialize_barber(barber), message="Thêm Barber mới thành công")


@router.put("/barbers/{barber_id}")
def update_barber(
    barber_id: int,
    payload: BarberUpdateRequest,
    db: Session = Depends(get_db),
    _: Dict[str, Any] = Depends(require_admin),
):
    """Cập nhật hồ sơ Barber trong MySQL."""
    barber = db.query(Barber).filter(Barber.barber_id == barber_id).first()
    if not barber:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=error("BARBER_NOT_FOUND", f"Không tìm thấy Barber có ID={barber_id}"),
        )

    if payload.status is not None:
        st = payload.status.strip().lower()
        if st not in VALID_BARBER_STATUSES:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=error("INVALID_STATUS", "Trạng thái Barber không hợp lệ."),
            )
        barber.status = st

    if payload.phone is not None:
        clean_phone = payload.phone.strip()
        dup = db.query(Barber).filter(Barber.phone == clean_phone, Barber.barber_id != barber_id).first()
        if dup:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=error("PHONE_ALREADY_EXISTS", "Số điện thoại này đã thuộc Barber khác."),
            )
        barber.phone = clean_phone

    if payload.full_name is not None:
        barber.full_name = payload.full_name.strip()
    if payload.email is not None:
        barber.email = payload.email.strip()
    if payload.specialty is not None:
        barber.specialties = payload.specialty.strip()
    if payload.experience_years is not None:
        barber.experience = payload.experience_years
    if payload.shift is not None:
        barber.shift = payload.shift.strip()
    if payload.commission_rate is not None:
        barber.commission_rate = payload.commission_rate

    db.commit()
    db.refresh(barber)
    return success(data=serialize_barber(barber), message="Cập nhật thông tin Barber thành công")


@router.patch("/barbers/{barber_id}/status")
def update_barber_status(
    barber_id: int,
    payload: BarberStatusPatchRequest,
    db: Session = Depends(get_db),
    _: Dict[str, Any] = Depends(require_admin),
):
    """Cập nhật nhanh trạng thái làm việc của Barber."""
    st = payload.status.strip().lower()
    if st not in VALID_BARBER_STATUSES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=error("INVALID_STATUS", f"Trạng thái Barber chỉ nhận: {', '.join(sorted(VALID_BARBER_STATUSES))}"),
        )
    barber = db.query(Barber).filter(Barber.barber_id == barber_id).first()
    if not barber:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=error("BARBER_NOT_FOUND", f"Không tìm thấy Barber có ID={barber_id}"),
        )
    barber.status = st
    db.commit()
    db.refresh(barber)
    return success(data=serialize_barber(barber), message="Cập nhật trạng thái Barber thành công")


@router.delete("/barbers/{barber_id}")
def delete_barber(
    barber_id: int,
    db: Session = Depends(get_db),
    _: Dict[str, Any] = Depends(require_admin),
):
    """Xóa hồ sơ Barber khỏi MySQL."""
    barber = db.query(Barber).filter(Barber.barber_id == barber_id).first()
    if not barber:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=error("BARBER_NOT_FOUND", f"Không tìm thấy Barber có ID={barber_id}"),
        )
    deleted_data = serialize_barber(barber)
    db.delete(barber)
    db.commit()
    return success(data=deleted_data, message="Xóa Barber thành công")
