"""Read-only business analytics over the synthetic database. Used by the API, MCP server and automations."""
from datetime import date, timedelta
from sqlalchemy import func
from sqlalchemy.orm import Session
from ..models import *


def sales_summary(db: Session, days: int = 30) -> dict:
    t = date.today()
    cur_start, prev_start = t - timedelta(days=days), t - timedelta(days=2 * days)

    def period(a, b):
        r = db.query(func.coalesce(func.sum(Sale.revenue_zar), 0), func.coalesce(func.sum(Sale.cost_zar), 0),
                     func.count(Sale.id)).filter(Sale.sale_date > a, Sale.sale_date <= b).one()
        return {"revenue_zar": round(r[0], 2), "gross_profit_zar": round(r[0] - r[1], 2), "transactions": r[2],
                "margin_pct": round((r[0] - r[1]) / r[0] * 100, 1) if r[0] else 0}
    cur, prev = period(cur_start, t), period(prev_start, cur_start)
    chg = round((cur["revenue_zar"] - prev["revenue_zar"]) / prev["revenue_zar"] * 100, 1) if prev["revenue_zar"] else None
    top = (db.query(Product.name, func.sum(Sale.revenue_zar).label("rev")).join(Sale, Sale.product_id == Product.id)
           .filter(Sale.sale_date > cur_start).group_by(Product.name).order_by(func.sum(Sale.revenue_zar).desc()).limit(5).all())
    reg = (db.query(Customer.region, func.sum(Sale.revenue_zar)).join(Sale, Sale.customer_id == Customer.id)
           .filter(Sale.sale_date > cur_start).group_by(Customer.region).order_by(func.sum(Sale.revenue_zar).desc()).all())
    return {"period_days": days, "current": cur, "previous": prev, "revenue_change_pct": chg,
            "top_products": [{"product": n, "revenue_zar": round(v, 2)} for n, v in top],
            "by_region": [{"region": n, "revenue_zar": round(v, 2)} for n, v in reg], "data_label": SYNTHETIC}


def supplier_performance(db: Session, supplier_id: int | None = None) -> list[dict]:
    q = db.query(Supplier)
    if supplier_id:
        q = q.filter(Supplier.id == supplier_id)
    out = []
    for s in q.all():
        pos = db.query(PurchaseOrder).filter(PurchaseOrder.supplier_id == s.id).all()
        closed = [p for p in pos if p.status == "delivered" and p.delivered_date]
        on_time = [p for p in closed if p.delivered_date <= p.expected_date]
        late_days = [(p.delivered_date - p.expected_date).days for p in closed if p.delivered_date > p.expected_date]
        ordered = sum(p.quantity_ordered for p in pos if p.status != "open")
        received = sum(p.quantity_received for p in pos if p.status != "open")
        overdue_open = [p for p in pos if p.status in ("open", "partial") and p.expected_date < date.today()]
        otd = round(len(on_time) / len(closed) * 100, 1) if closed else None
        fill = round(received / ordered * 100, 1) if ordered else None
        risk = "high" if (otd is not None and otd < 70) or (fill is not None and fill < 85) or len(overdue_open) >= 2 else \
               "medium" if (otd is not None and otd < 85) or overdue_open else "low"
        out.append({"supplier_id": s.id, "name": s.name, "category": s.category, "quality_rating": s.quality_rating,
                    "payment_terms_days": s.payment_terms_days, "orders": len(pos), "on_time_delivery_pct": otd,
                    "fill_rate_pct": fill, "avg_days_late": round(sum(late_days) / len(late_days), 1) if late_days else 0,
                    "overdue_or_partial_orders": [p.po_number for p in overdue_open],
                    "spend_zar": round(sum(p.total_zar for p in pos), 2), "risk": risk, "data_label": SYNTHETIC})
    return sorted(out, key=lambda x: {"high": 0, "medium": 1, "low": 2}[x["risk"]])


def inventory_summary(db: Session) -> dict:
    rows = db.query(Inventory, Product).join(Product, Inventory.product_id == Product.id).all()
    items, low = [], []
    for inv, p in rows:
        days_cover = round(inv.quantity_on_hand / inv.avg_daily_sales, 1) if inv.avg_daily_sales else None
        item = {"sku": p.sku, "product": p.name, "on_hand": inv.quantity_on_hand, "reorder_level": inv.reorder_level,
                "days_cover": days_cover, "supplier": p.supplier.name,
                "suggested_order_qty": max(inv.reorder_level * 2 - inv.quantity_on_hand, 0)}
        items.append(item)
        if inv.quantity_on_hand <= inv.reorder_level:
            low.append(item)
    stock_value = sum(i.quantity_on_hand * p.unit_cost for i, p in rows)
    return {"sku_count": len(items), "stock_value_zar": round(stock_value, 2), "low_stock": sorted(low, key=lambda x: x["days_cover"] or 0),
            "items": items, "data_label": SYNTHETIC}


def operations_overview(db: Session) -> dict:
    s = sales_summary(db, 30)
    inv = inventory_summary(db)
    sup = supplier_performance(db)
    return {"sales": s, "inventory_low_stock_count": len(inv["low_stock"]), "stock_value_zar": inv["stock_value_zar"],
            "high_risk_suppliers": [x["name"] for x in sup if x["risk"] == "high"],
            "open_purchase_orders": db.query(PurchaseOrder).filter(PurchaseOrder.status.in_(["open", "partial"])).count(),
            "data_label": SYNTHETIC}
