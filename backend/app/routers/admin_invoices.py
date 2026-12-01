"""3. API Quản lý hóa đơn (Invoice Management API – lưu MySQL qua SQLAlchemy) – Phụ trách: Trần Văn Thắng."""
from datetime import datetime
import json
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.invoice import Invoice
from app.routers.admin_users import require_admin
from app.utils.response import error, success

router = APIRouter(tags=["Admin - 3. Quản lý hóa đơn"])

VALID_PAYMENT_STATUSES = {"paid", "unpaid", "refunded"}
VALID_PAYMENT_METHODS = {"cash", "transfer", "card"}


class InvoiceItemPayload(BaseModel):
    service_name: str = Field(..., description="Tên dịch vụ hoặc sản phẩm")
    quantity: int = Field(default=1, ge=1, description="Số lượng")
    unit_price: int = Field(..., ge=0, description="Đơn giá (VNĐ)")


class InvoiceCreateRequest(BaseModel):
    appointment_code: str = Field(default="BK-2026-105", description="Mã lịch hẹn liên kết")
    customer_name: str = Field(..., min_length=2, description="Tên khách hàng")
    customer_phone: str = Field(..., min_length=8, description="Số điện thoại khách hàng")
    barber_name: str = Field(..., description="Tên Barber thực hiện")
    items: List[InvoiceItemPayload] = Field(..., min_length=1, description="Danh sách dịch vụ sử dụng")
    discount: int = Field(default=0, ge=0, description="Số tiền giảm giá (VNĐ)")
    payment_method: str = Field(default="transfer", description="cash | transfer | card")
    payment_status: str = Field(default="paid", description="paid | unpaid | refunded")
    notes: Optional[str] = Field(default="")


class InvoiceStatusPatchRequest(BaseModel):
    payment_status: str = Field(..., description="paid | unpaid | refunded")
    payment_method: Optional[str] = Field(default=None, description="cash | transfer | card")
    notes: Optional[str] = None


def serialize_invoice(inv: Invoice) -> Dict[str, Any]:
    created_dt = inv.created_at or datetime.now()
    created_str = created_dt.strftime("%Y-%m-%d %H:%M")
    try:
        items = json.loads(inv.items_json) if inv.items_json else []
    except Exception:
        items = []

    return {
        "id": inv.invoice_id,
        "invoice_code": inv.invoice_code or f"INV-2026-{inv.invoice_id:03d}",
        "appointment_code": inv.appointment_code or f"BK-2026-{inv.appointment_id or inv.invoice_id}",
        "customer_name": inv.customer_name or (inv.customer.full_name if inv.customer else "Khách hàng"),
        "customer_phone": inv.customer_phone or (inv.customer.phone if inv.customer else ""),
        "barber_name": inv.barber_name or "",
        "created_at": created_str,
        "date": created_dt.strftime("%Y-%m-%d"),
        "payment_method": (inv.payment_method or "transfer").lower(),
        "payment_status": (inv.payment_status or "unpaid").lower(),
        "subtotal": int(round(float(inv.subtotal or inv.total_amount or 0))),
        "discount": int(round(float(inv.discount or 0))),
        "total": int(round(float(inv.total_amount or 0))),
        "notes": inv.notes or "",
        "items": items,
    }


@router.get("/invoices")
def list_invoices(
    search: Optional[str] = Query(default=None, description="Tìm theo mã HĐ, mã lịch hẹn, tên khách hàng, SĐT"),
    payment_status: Optional[str] = Query(default=None, alias="status", description="paid | unpaid | refunded"),
    payment_method: Optional[str] = Query(default=None, description="cash | transfer | card"),
    date: Optional[str] = Query(default=None, description="Lọc theo ngày tạo (YYYY-MM-DD)"),
    db: Session = Depends(get_db),
    _: Dict[str, Any] = Depends(require_admin),
):
    """Lấy danh sách hóa đơn từ MySQL kèm bộ lọc và tổng hợp doanh thu hóa đơn."""
    all_invoices = [serialize_invoice(i) for i in db.query(Invoice).order_by(Invoice.invoice_id.desc()).all()]
    items = list(all_invoices)

    if search:
        kw = search.strip().lower()
        items = [
            inv for inv in items
            if kw in inv["invoice_code"].lower()
            or kw in inv["appointment_code"].lower()
            or kw in inv["customer_name"].lower()
            or kw in inv["customer_phone"].lower()
            or kw in inv["barber_name"].lower()
        ]

    if payment_status and payment_status.lower() != "all":
        items = [inv for inv in items if inv["payment_status"] == payment_status.lower()]

    if payment_method and payment_method.lower() != "all":
        items = [inv for inv in items if inv["payment_method"] == payment_method.lower()]

    if date:
        items = [inv for inv in items if inv["date"] == date]

    summary = {
        "total_invoices": len(all_invoices),
        "paid_amount": sum(i["total"] for i in all_invoices if i["payment_status"] == "paid"),
        "unpaid_amount": sum(i["total"] for i in all_invoices if i["payment_status"] == "unpaid"),
        "refunded_amount": sum(i["total"] for i in all_invoices if i["payment_status"] == "refunded"),
    }

    return success(
        data={"items": items, "total": len(items), "summary": summary},
        message="Lấy danh sách hóa đơn thành công",
    )


@router.get("/invoices/{invoice_id}")
def get_invoice_detail(
    invoice_id: int,
    db: Session = Depends(get_db),
    _: Dict[str, Any] = Depends(require_admin),
):
    """Xem chi tiết một hóa đơn."""
    inv = db.query(Invoice).filter(Invoice.invoice_id == invoice_id).first()
    if not inv:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=error("INVOICE_NOT_FOUND", f"Không tìm thấy hóa đơn có ID={invoice_id}"),
        )
    return success(data=serialize_invoice(inv), message="Lấy chi tiết hóa đơn thành công")


@router.post("/invoices", status_code=status.HTTP_201_CREATED)
def create_invoice(
    payload: InvoiceCreateRequest,
    db: Session = Depends(get_db),
    _: Dict[str, Any] = Depends(require_admin),
):
    """Tạo hóa đơn thanh toán mới và lưu vào bảng `invoices` trong MySQL."""
    p_status = payload.payment_status.strip().lower()
    if p_status not in VALID_PAYMENT_STATUSES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=error("INVALID_PAYMENT_STATUS", "Trạng thái thanh toán chỉ nhận: paid, unpaid, refunded."),
        )

    p_method = payload.payment_method.strip().lower()
    if p_method not in VALID_PAYMENT_METHODS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=error("INVALID_PAYMENT_METHOD", "Phương thức thanh toán chỉ nhận: cash, transfer, card."),
        )

    items_data = [item.model_dump() for item in payload.items]
    subtotal = sum(i["quantity"] * i["unit_price"] for i in items_data)
    total = max(0, subtotal - payload.discount)

    inv = Invoice(
        appointment_code=payload.appointment_code.strip(),
        customer_name=payload.customer_name.strip(),
        customer_phone=payload.customer_phone.strip(),
        barber_name=payload.barber_name.strip(),
        subtotal=subtotal,
        discount=payload.discount,
        total_amount=total,
        payment_method=p_method,
        payment_status=p_status,
        notes=(payload.notes or "").strip(),
        items_json=json.dumps(items_data, ensure_ascii=False),
        created_at=datetime.now(),
    )
    db.add(inv)
    db.flush()
    inv.invoice_code = f"INV-2026-{inv.invoice_id:03d}"
    db.commit()
    db.refresh(inv)
    return success(data=serialize_invoice(inv), message="Tạo hóa đơn mới thành công")


@router.patch("/invoices/{invoice_id}/status")
def update_invoice_status(
    invoice_id: int,
    payload: InvoiceStatusPatchRequest,
    db: Session = Depends(get_db),
    _: Dict[str, Any] = Depends(require_admin),
):
    """Cập nhật trạng thái thanh toán của hóa đơn trong MySQL."""
    p_status = payload.payment_status.strip().lower()
    if p_status not in VALID_PAYMENT_STATUSES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=error("INVALID_PAYMENT_STATUS", "Trạng thái thanh toán chỉ nhận: paid, unpaid, refunded."),
        )

    inv = db.query(Invoice).filter(Invoice.invoice_id == invoice_id).first()
    if not inv:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=error("INVOICE_NOT_FOUND", f"Không tìm thấy hóa đơn có ID={invoice_id}"),
        )

    inv.payment_status = p_status
    if payload.payment_method:
        method = payload.payment_method.strip().lower()
        if method not in VALID_PAYMENT_METHODS:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=error("INVALID_PAYMENT_METHOD", "Phương thức thanh toán không hợp lệ."),
            )
        inv.payment_method = method
    if payload.notes is not None:
        inv.notes = payload.notes.strip()

    db.commit()
    db.refresh(inv)
    return success(data=serialize_invoice(inv), message="Cập nhật trạng thái hóa đơn thành công")


@router.delete("/invoices/{invoice_id}")
def delete_invoice(
    invoice_id: int,
    db: Session = Depends(get_db),
    _: Dict[str, Any] = Depends(require_admin),
):
    """Xóa hóa đơn khỏi MySQL theo ID."""
    inv = db.query(Invoice).filter(Invoice.invoice_id == invoice_id).first()
    if not inv:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=error("INVOICE_NOT_FOUND", f"Không tìm thấy hóa đơn có ID={invoice_id}"),
        )
    deleted_data = serialize_invoice(inv)
    db.delete(inv)
    db.commit()
    return success(data=deleted_data, message="Xóa hóa đơn thành công")
