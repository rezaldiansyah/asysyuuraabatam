"""API endpoints for Finance: Buku & Seragam (Master Items, Stock, Orders, Status Tracking, History)."""
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy import or_
from sqlalchemy.orm import Session, joinedload

import models
from database import get_db
from deps import get_current_user

router = APIRouter(prefix="/finance/store", tags=["Finance - Buku & Seragam"])

WIB = timezone(timedelta(hours=7))

VALID_ITEM_TYPES = {"BUKU", "SERAGAM"}
VALID_ORDER_STATUSES = {
    "ORDER_MASUK",
    "MENUNGGU_BAYAR",
    "LUNAS",
    "SIAP_DIAMBIL",
    "SERAH_TERIMA",
    "DIBATALKAN",
}


def _now_wib() -> datetime:
    return datetime.now(WIB).replace(tzinfo=None)


class StoreItemCreate(BaseModel):
    name: str
    item_type: str = "BUKU"
    sku: Optional[str] = None
    unit_id: Optional[int] = None
    level: Optional[int] = None
    variant: Optional[str] = None
    price: int = 0
    stock: int = 0
    min_stock: int = 5
    notes: Optional[str] = None


class StoreItemUpdate(BaseModel):
    name: Optional[str] = None
    item_type: Optional[str] = None
    sku: Optional[str] = None
    unit_id: Optional[int] = None
    level: Optional[int] = None
    variant: Optional[str] = None
    price: Optional[int] = None
    min_stock: Optional[int] = None
    is_active: Optional[bool] = None
    notes: Optional[str] = None


class StockAdjustRequest(BaseModel):
    change_qty: int
    reason: str = "RESTOCK"  # RESTOCK | ADJUSTMENT
    notes: Optional[str] = None


class OrderItemInput(BaseModel):
    item_id: int
    qty: int = 1


class StoreOrderCreate(BaseModel):
    student_id: int
    items: List[OrderItemInput]
    initial_status: str = "ORDER_MASUK"
    payment_method: Optional[str] = None
    notes: Optional[str] = None


class OrderStatusUpdateRequest(BaseModel):
    status: str
    payment_method: Optional[str] = None
    receiver_name: Optional[str] = None
    notes: Optional[str] = None


def _format_item(item: models.StoreItem) -> Dict[str, Any]:
    return {
        "id": item.id,
        "name": item.name,
        "item_type": item.item_type,
        "sku": item.sku,
        "unit_id": item.unit_id,
        "unit_name": item.unit.name if item.unit else "Semua Unit",
        "level": item.level,
        "variant": item.variant,
        "price": item.price,
        "stock": item.stock,
        "min_stock": item.min_stock,
        "is_low_stock": item.stock <= item.min_stock,
        "is_active": item.is_active,
        "notes": item.notes,
        "created_at": item.created_at.isoformat() if item.created_at else None,
        "updated_at": item.updated_at.isoformat() if item.updated_at else None,
    }


def _format_order(order: models.StoreOrder, include_logs: bool = False) -> Dict[str, Any]:
    st = order.student
    classroom_name = st.classroom.name if st and st.classroom else None
    data = {
        "id": order.id,
        "order_number": order.order_number,
        "student_id": order.student_id,
        "student_name": st.full_name if st else f"Siswa #{order.student_id}",
        "student_nis": st.nis if st else None,
        "classroom_name": classroom_name,
        "unit_id": order.unit_id,
        "unit_name": order.unit.name if order.unit else (st.unit.name if st and st.unit else "-"),
        "total_amount": order.total_amount,
        "status": order.status,
        "payment_method": order.payment_method,
        "paid_at": order.paid_at.isoformat() if order.paid_at else None,
        "handover_at": order.handover_at.isoformat() if order.handover_at else None,
        "receiver_name": order.receiver_name,
        "handover_by": order.handover_by,
        "notes": order.notes,
        "created_by_name": order.created_by_name,
        "created_at": order.created_at.isoformat() if order.created_at else None,
        "updated_at": order.updated_at.isoformat() if order.updated_at else None,
        "items": [
            {
                "id": it.id,
                "item_id": it.item_id,
                "item_name": it.item_name,
                "item_type": it.item_type,
                "variant": it.variant,
                "qty": it.qty,
                "unit_price": it.unit_price,
                "subtotal": it.subtotal,
            }
            for it in (order.items or [])
        ],
    }
    if include_logs:
        data["status_logs"] = [
            {
                "id": lg.id,
                "from_status": lg.from_status,
                "to_status": lg.to_status,
                "notes": lg.notes,
                "changed_by": lg.changed_by,
                "changed_at": lg.changed_at.isoformat() if lg.changed_at else None,
            }
            for lg in (order.status_logs or [])
        ]
    return data


@router.get("/summary")
async def get_store_summary(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    items = db.query(models.StoreItem).filter(models.StoreItem.is_active == True).all()
    low_stock_count = sum(1 for it in items if it.stock <= it.min_stock)

    orders = db.query(models.StoreOrder).all()
    active_orders = [o for o in orders if o.status not in ("SERAH_TERIMA", "DIBATALKAN")]
    completed_orders = [o for o in orders if o.status == "SERAH_TERIMA"]
    paid_revenue = sum(
        o.total_amount for o in orders if o.status in ("LUNAS", "SIAP_DIAMBIL", "SERAH_TERIMA")
    )

    return {
        "total_items": len(items),
        "total_books": sum(1 for it in items if it.item_type == "BUKU"),
        "total_uniforms": sum(1 for it in items if it.item_type == "SERAGAM"),
        "low_stock_count": low_stock_count,
        "active_orders_count": len(active_orders),
        "completed_orders_count": len(completed_orders),
        "paid_revenue": paid_revenue,
    }


@router.get("/items")
async def list_store_items(
    item_type: Optional[str] = None,
    unit_id: Optional[int] = None,
    search: Optional[str] = None,
    active_only: bool = True,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    query = db.query(models.StoreItem).options(joinedload(models.StoreItem.unit))
    if active_only:
        query = query.filter(models.StoreItem.is_active == True)
    if item_type and item_type.upper() in VALID_ITEM_TYPES:
        query = query.filter(models.StoreItem.item_type == item_type.upper())
    if unit_id:
        query = query.filter(or_(models.StoreItem.unit_id == unit_id, models.StoreItem.unit_id.is_(None)))
    if search:
        s = f"%{search.strip()}%"
        query = query.filter(
            or_(
                models.StoreItem.name.ilike(s),
                models.StoreItem.sku.ilike(s),
                models.StoreItem.variant.ilike(s),
            )
        )
    items = query.order_by(models.StoreItem.item_type.asc(), models.StoreItem.name.asc()).all()
    return [_format_item(it) for it in items]


@router.post("/items")
async def create_store_item(
    payload: StoreItemCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    item_type = (payload.item_type or "BUKU").strip().upper()
    if item_type not in VALID_ITEM_TYPES:
        raise HTTPException(status_code=400, detail="Jenis item harus BUKU atau SERAGAM.")

    item = models.StoreItem(
        name=payload.name.strip(),
        item_type=item_type,
        sku=payload.sku.strip() if payload.sku else None,
        unit_id=payload.unit_id,
        level=payload.level,
        variant=payload.variant.strip() if payload.variant else None,
        price=max(0, payload.price),
        stock=max(0, payload.stock),
        min_stock=max(0, payload.min_stock),
        notes=payload.notes,
        created_at=_now_wib(),
        updated_at=_now_wib(),
    )
    db.add(item)
    db.flush()

    if item.stock > 0:
        db.add(
            models.StoreStockLog(
                item_id=item.id,
                change_qty=item.stock,
                balance_after=item.stock,
                reason="INITIAL",
                notes="Stok awal master item",
                created_by_name=current_user.full_name,
                created_at=_now_wib(),
            )
        )

    db.commit()
    reloaded = db.query(models.StoreItem).options(joinedload(models.StoreItem.unit)).filter(models.StoreItem.id == item.id).first()
    return _format_item(reloaded)


@router.put("/items/{item_id}")
async def update_store_item(
    item_id: int,
    payload: StoreItemUpdate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    item = db.query(models.StoreItem).filter(models.StoreItem.id == item_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Item tidak ditemukan.")

    data = payload.dict(exclude_unset=True)
    if "item_type" in data and data["item_type"]:
        data["item_type"] = data["item_type"].strip().upper()
        if data["item_type"] not in VALID_ITEM_TYPES:
            raise HTTPException(status_code=400, detail="Jenis item harus BUKU atau SERAGAM.")
    for k, v in data.items():
        setattr(item, k, v)
    item.updated_at = _now_wib()
    db.commit()
    reloaded = db.query(models.StoreItem).options(joinedload(models.StoreItem.unit)).filter(models.StoreItem.id == item.id).first()
    return _format_item(reloaded)


@router.post("/items/{item_id}/stock")
async def adjust_item_stock(
    item_id: int,
    payload: StockAdjustRequest,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    item = db.query(models.StoreItem).filter(models.StoreItem.id == item_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Item tidak ditemukan.")

    new_stock = item.stock + payload.change_qty
    if new_stock < 0:
        raise HTTPException(status_code=400, detail=f"Stok tidak boleh minus (stok saat ini: {item.stock}).")

    item.stock = new_stock
    item.updated_at = _now_wib()
    db.add(
        models.StoreStockLog(
            item_id=item.id,
            change_qty=payload.change_qty,
            balance_after=new_stock,
            reason=payload.reason or "RESTOCK",
            notes=payload.notes,
            created_by_name=current_user.full_name,
            created_at=_now_wib(),
        )
    )
    db.commit()
    reloaded = db.query(models.StoreItem).options(joinedload(models.StoreItem.unit)).filter(models.StoreItem.id == item.id).first()
    return _format_item(reloaded)


@router.get("/items/{item_id}/stock-logs")
async def get_item_stock_logs(
    item_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    logs = (
        db.query(models.StoreStockLog)
        .filter(models.StoreStockLog.item_id == item_id)
        .order_by(models.StoreStockLog.created_at.desc())
        .limit(50)
        .all()
    )
    return [
        {
            "id": lg.id,
            "change_qty": lg.change_qty,
            "balance_after": lg.balance_after,
            "reason": lg.reason,
            "reference_order_id": lg.reference_order_id,
            "notes": lg.notes,
            "created_by_name": lg.created_by_name,
            "created_at": lg.created_at.isoformat() if lg.created_at else None,
        }
        for lg in logs
    ]


@router.delete("/items/{item_id}")
async def delete_store_item(
    item_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    item = db.query(models.StoreItem).filter(models.StoreItem.id == item_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Item tidak ditemukan.")
    item.is_active = False
    item.updated_at = _now_wib()
    db.commit()
    return {"message": f"Item '{item.name}' dinonaktifkan."}


@router.get("/orders")
async def list_store_orders(
    status: Optional[str] = None,
    unit_id: Optional[int] = None,
    search: Optional[str] = None,
    history_only: bool = False,
    active_only: bool = False,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    query = db.query(models.StoreOrder).options(
        joinedload(models.StoreOrder.student).joinedload(models.Student.classroom),
        joinedload(models.StoreOrder.student).joinedload(models.Student.unit),
        joinedload(models.StoreOrder.unit),
        joinedload(models.StoreOrder.items),
    )
    if status and status.upper() in VALID_ORDER_STATUSES:
        query = query.filter(models.StoreOrder.status == status.upper())
    elif history_only:
        query = query.filter(models.StoreOrder.status.in_(["SERAH_TERIMA", "DIBATALKAN"]))
    elif active_only:
        query = query.filter(~models.StoreOrder.status.in_(["SERAH_TERIMA", "DIBATALKAN"]))

    if unit_id:
        query = query.filter(models.StoreOrder.unit_id == unit_id)

    orders = query.order_by(models.StoreOrder.created_at.desc()).all()
    if search:
        s = search.strip().lower()
        orders = [
            o
            for o in orders
            if s in (o.order_number or "").lower()
            or s in (o.student.full_name if o.student else "").lower()
            or s in (o.student.nis or "" if o.student else "").lower()
        ]
    return [_format_order(o, include_logs=False) for o in orders]


@router.get("/orders/{order_id}")
async def get_store_order_detail(
    order_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    order = (
        db.query(models.StoreOrder)
        .options(
            joinedload(models.StoreOrder.student).joinedload(models.Student.classroom),
            joinedload(models.StoreOrder.student).joinedload(models.Student.unit),
            joinedload(models.StoreOrder.unit),
            joinedload(models.StoreOrder.items),
            joinedload(models.StoreOrder.status_logs),
        )
        .filter(models.StoreOrder.id == order_id)
        .first()
    )
    if not order:
        raise HTTPException(status_code=404, detail="Pesanan tidak ditemukan.")
    return _format_order(order, include_logs=True)


@router.post("/orders")
async def create_store_order(
    payload: StoreOrderCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    student = db.query(models.Student).filter(models.Student.id == payload.student_id).first()
    if not student:
        raise HTTPException(status_code=404, detail="Data siswa tidak ditemukan.")
    if not payload.items:
        raise HTTPException(status_code=400, detail="Pilih minimal 1 item buku atau seragam.")

    initial_status = (payload.initial_status or "ORDER_MASUK").strip().upper()
    if initial_status not in VALID_ORDER_STATUSES or initial_status == "DIBATALKAN":
        initial_status = "ORDER_MASUK"

    now = _now_wib()
    order_items_to_add: List[models.StoreOrderItem] = []
    total_amount = 0

    for req_item in payload.items:
        if req_item.qty <= 0:
            raise HTTPException(status_code=400, detail="Jumlah item minimal 1.")
        db_item = db.query(models.StoreItem).filter(models.StoreItem.id == req_item.item_id).first()
        if not db_item:
            raise HTTPException(status_code=404, detail=f"Item ID {req_item.item_id} tidak ditemukan.")
        if db_item.stock < req_item.qty:
            raise HTTPException(
                status_code=400,
                detail=f"Stok '{db_item.name}' tidak mencukupi (tersedia: {db_item.stock}, diminta: {req_item.qty}).",
            )

        subtotal = db_item.price * req_item.qty
        total_amount += subtotal
        order_items_to_add.append(
            models.StoreOrderItem(
                item_id=db_item.id,
                item_name=db_item.name,
                item_type=db_item.item_type,
                variant=db_item.variant,
                qty=req_item.qty,
                unit_price=db_item.price,
                subtotal=subtotal,
            )
        )

    date_prefix = now.strftime("%Y%m%d")
    count_today = db.query(models.StoreOrder).filter(
        models.StoreOrder.order_number.like(f"ORD-{date_prefix}-%")
    ).count()
    order_number = f"ORD-{date_prefix}-{count_today + 1:04d}"

    order = models.StoreOrder(
        order_number=order_number,
        student_id=student.id,
        unit_id=student.unit_id,
        total_amount=total_amount,
        status=initial_status,
        payment_method=payload.payment_method,
        paid_at=now if initial_status in ("LUNAS", "SIAP_DIAMBIL", "SERAH_TERIMA") else None,
        notes=payload.notes,
        created_by_name=current_user.full_name,
        created_at=now,
        updated_at=now,
    )
    db.add(order)
    db.flush()

    for oi in order_items_to_add:
        oi.order_id = order.id
        db.add(oi)
        # Deduct stock and record stock log
        db_item = db.query(models.StoreItem).filter(models.StoreItem.id == oi.item_id).first()
        db_item.stock -= oi.qty
        db_item.updated_at = now
        db.add(
            models.StoreStockLog(
                item_id=db_item.id,
                change_qty=-oi.qty,
                balance_after=db_item.stock,
                reason="ORDER",
                reference_order_id=order.id,
                notes=f"Pesanan {order_number} ({student.full_name})",
                created_by_name=current_user.full_name,
                created_at=now,
            )
        )

    db.add(
        models.StoreOrderStatusLog(
            order_id=order.id,
            from_status=None,
            to_status=initial_status,
            notes=payload.notes or "Pesanan baru dibuat",
            changed_by=current_user.full_name,
            changed_at=now,
        )
    )
    db.commit()

    reloaded = (
        db.query(models.StoreOrder)
        .options(
            joinedload(models.StoreOrder.student).joinedload(models.Student.classroom),
            joinedload(models.StoreOrder.student).joinedload(models.Student.unit),
            joinedload(models.StoreOrder.unit),
            joinedload(models.StoreOrder.items),
            joinedload(models.StoreOrder.status_logs),
        )
        .filter(models.StoreOrder.id == order.id)
        .first()
    )
    return _format_order(reloaded, include_logs=True)


@router.put("/orders/{order_id}/status")
async def update_store_order_status(
    order_id: int,
    payload: OrderStatusUpdateRequest,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    order = (
        db.query(models.StoreOrder)
        .options(joinedload(models.StoreOrder.items))
        .filter(models.StoreOrder.id == order_id)
        .first()
    )
    if not order:
        raise HTTPException(status_code=404, detail="Pesanan tidak ditemukan.")

    new_status = (payload.status or "").strip().upper()
    if new_status not in VALID_ORDER_STATUSES:
        raise HTTPException(status_code=400, detail="Status pesanan tidak valid.")

    old_status = order.status
    if old_status == new_status:
        return {"message": "Status tidak berubah."}
    if old_status == "DIBATALKAN":
        raise HTTPException(status_code=400, detail="Pesanan yang sudah dibatalkan tidak dapat diubah lagi.")

    now = _now_wib()

    # Restore stock if cancelled
    if new_status == "DIBATALKAN":
        for oi in order.items:
            db_item = db.query(models.StoreItem).filter(models.StoreItem.id == oi.item_id).first()
            if db_item:
                db_item.stock += oi.qty
                db_item.updated_at = now
                db.add(
                    models.StoreStockLog(
                        item_id=db_item.id,
                        change_qty=oi.qty,
                        balance_after=db_item.stock,
                        reason="CANCEL_RESTORE",
                        reference_order_id=order.id,
                        notes=f"Pengembalian stok karena pembatalan {order.order_number}",
                        created_by_name=current_user.full_name,
                        created_at=now,
                    )
                )

    if new_status in ("LUNAS", "SIAP_DIAMBIL", "SERAH_TERIMA") and not order.paid_at:
        order.paid_at = now
    if payload.payment_method:
        order.payment_method = payload.payment_method

    if new_status == "SERAH_TERIMA":
        order.handover_at = now
        order.handover_by = current_user.full_name
        if payload.receiver_name:
            order.receiver_name = payload.receiver_name

    order.status = new_status
    order.updated_at = now

    db.add(
        models.StoreOrderStatusLog(
            order_id=order.id,
            from_status=old_status,
            to_status=new_status,
            notes=payload.notes,
            changed_by=current_user.full_name,
            changed_at=now,
        )
    )
    db.commit()

    reloaded = (
        db.query(models.StoreOrder)
        .options(
            joinedload(models.StoreOrder.student).joinedload(models.Student.classroom),
            joinedload(models.StoreOrder.student).joinedload(models.Student.unit),
            joinedload(models.StoreOrder.unit),
            joinedload(models.StoreOrder.items),
            joinedload(models.StoreOrder.status_logs),
        )
        .filter(models.StoreOrder.id == order.id)
        .first()
    )
    return _format_order(reloaded, include_logs=True)
