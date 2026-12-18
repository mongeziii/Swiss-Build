"""Synthetic demo data. Every record is fictional and clearly labelled; none is real Swiss Build data."""
import random
from datetime import date, timedelta, datetime
from sqlalchemy.orm import Session
from .models import *
from .security import hash_password

TODAY = date.today


def seed(db: Session, demo_password: str = "ChangeMe!2026") -> None:
    if db.query(Employee).first():
        return
    rnd = random.Random(42)
    depts = ["Executive Office", "Finance and Administration", "Procurement and Suppliers",
             "Warehouse Operations", "Human Resources", "Sales and Customer Management"]
    heads = ["Demo Director", "Demo Finance Manager", "Demo Procurement Manager",
             "Demo Warehouse Manager", "Demo HR Manager", "Demo Sales Manager"]
    d = [Department(name=n, head=h) for n, h in zip(depts, heads)]
    db.add_all(d); db.flush()
    pw = hash_password(demo_password)
    people = [
        ("Demo Director", "director@demo.swissbuild.example", "director", "Executive Director", 0),
        ("Demo Finance Manager", "finance@demo.swissbuild.example", "manager", "Finance Manager", 1),
        ("Demo Procurement Manager", "procurement@demo.swissbuild.example", "manager", "Procurement Manager", 2),
        ("Demo Warehouse Manager", "warehouse@demo.swissbuild.example", "manager", "Warehouse Manager", 3),
        ("Demo Storeman", "staff@demo.swissbuild.example", "staff", "Storeman", 3),
        ("Demo Internal Auditor", "auditor@demo.swissbuild.example", "auditor", "Internal Auditor", 1),
    ]
    for n, e, r, t, di in people:
        db.add(Employee(name=n, email=e, role=r, title=t, department_id=d[di].id, password_hash=pw))

    sup_defs = [
        ("Demo Cement & Aggregates (Pty) Ltd", "Cement", 30, 4.4), ("Demo Steel Works SA", "Steel", 45, 3.8),
        ("Demo Timber Traders", "Timber", 30, 4.1), ("Demo Paint Manufacturers", "Paint", 30, 4.6),
        ("Demo Electrical Wholesale", "Electrical", 60, 3.5), ("Demo Plumbing Imports", "Plumbing", 45, 3.2),
    ]
    sups = [Supplier(name=n, contact_email=f"orders@{n.split()[1].lower().strip('&')}.demo.example",
                     category=c, payment_terms_days=t, quality_rating=q) for n, c, t, q in sup_defs]
    db.add_all(sups); db.flush()

    prod_defs = [
        ("CEM-50", "Cement 50kg bag", "Cement", 85, 119, 0), ("CEM-32", "Cement 32.5N 50kg", "Cement", 78, 109, 0),
        ("STL-Y12", "Reinforcing bar Y12 6m", "Steel", 140, 189, 1), ("STL-MSH", "Mesh 2.4x6m", "Steel", 620, 829, 1),
        ("TMB-38", "SA Pine 38x114 3.0m", "Timber", 98, 139, 2), ("TMB-PLY", "Plywood 18mm 2.4x1.2m", "Timber", 410, 559, 2),
        ("PNT-20", "PVA paint 20L white", "Paint", 590, 799, 3), ("PNT-5", "Roof paint 5L", "Paint", 310, 429, 3),
        ("ELC-CBL", "Electrical cable 2.5mm 100m", "Electrical", 980, 1349, 4), ("ELC-DB", "Distribution board 12 way", "Electrical", 520, 739, 4),
        ("PLB-PVC", "PVC pipe 110mm 6m", "Plumbing", 215, 299, 5), ("PLB-GEY", "Geyser 150L", "Plumbing", 3150, 4290, 5),
    ]
    prods = [Product(sku=s, name=n, category=c, unit_cost=uc, unit_price=up, supplier_id=sups[si].id) for s, n, c, uc, up, si in prod_defs]
    db.add_all(prods); db.flush()
    # a few deliberately low items so alerts have something real to find
    low = {"CEM-32", "STL-MSH", "PLB-GEY", "PNT-5"}
    for p in prods:
        adr = rnd.uniform(6, 40)
        rl = int(adr * 7)
        qty = int(rl * rnd.uniform(0.2, 0.8)) if p.sku in low else int(rl * rnd.uniform(1.5, 4))
        db.add(Inventory(product_id=p.id, quantity_on_hand=qty, reorder_level=rl, avg_daily_sales=round(adr, 1)))

    t = date.today()
    # purchase orders over the last 90 days; weaker suppliers deliver late / short
    reliability = [0.95, 0.7, 0.88, 0.97, 0.6, 0.5]
    n = 1
    for i, s in enumerate(sups):
        for k in range(8):
            od = t - timedelta(days=rnd.randint(5, 90))
            exp = od + timedelta(days=rnd.randint(7, 14))
            qty = rnd.randint(100, 800)
            total = round(qty * rnd.uniform(80, 900), 2)
            if exp > t:
                status, deliv, rec = "open", None, 0
            elif rnd.random() < reliability[i]:
                late = 0 if rnd.random() < reliability[i] else rnd.randint(1, 5)
                status, deliv, rec = "delivered", exp + timedelta(days=late), qty
            elif rnd.random() < 0.5:
                status, deliv, rec = "partial", None, int(qty * rnd.uniform(0.4, 0.8))
            else:
                status, deliv, rec = "delivered", exp + timedelta(days=rnd.randint(4, 14)), qty
            db.add(PurchaseOrder(po_number=f"DEMO-PO-{n:04d}", supplier_id=s.id, order_date=od, expected_date=exp,
                                 delivered_date=deliv, status=status, quantity_ordered=qty, quantity_received=rec, total_zar=total))
            n += 1

    regions = ["Durban", "Pietermaritzburg", "Richards Bay", "Ballito", "Port Shepstone"]
    segs = ["Contractor", "Retail", "Developer", "Municipal"]
    custs = [Customer(name=f"Demo Customer {i+1}", region=rnd.choice(regions), segment=rnd.choice(segs)) for i in range(25)]
    db.add_all(custs); db.flush()
    for day in range(60):
        dt = t - timedelta(days=day)
        if dt.weekday() == 6:
            continue
        for _ in range(rnd.randint(8, 16)):
            p = rnd.choice(prods); q = rnd.randint(1, 40)
            # trend: recent 30 days slightly stronger than prior 30
            boost = 1.12 if day < 30 else 1.0
            db.add(Sale(sale_date=dt, customer_id=rnd.choice(custs).id, product_id=p.id, quantity=q,
                        revenue_zar=round(q * p.unit_price * boost, 2), cost_zar=round(q * p.unit_cost, 2)))

    docs = [
        ("Demo Supplier Agreement - Steel Works", "contract", "Procurement and Suppliers", "confidential",
         "Supply agreement between Demo Steel Works SA and Swiss Build (demo). Effective 1 March 2026. Payment terms 45 days. "
         "Annual volume commitment ZAR 4 200 000. Late delivery penalty 1.5% per week capped at 6%. Termination notice 90 days. "
         "Contact: orders@steel.demo.example. Review date 28 February 2027."),
        ("Demo Warehouse Safety Inspection Q4", "report", "Warehouse Operations", "internal",
         "Quarterly inspection of Durban warehouse (demo). Two forklift service items overdue by 14 days. Fire extinguisher "
         "certification due 15 January 2027. Racking bay C3 requires repair estimated ZAR 38 500. Action owner: Demo Warehouse Manager."),
        ("Demo Staff Leave Policy 2026", "policy", "Human Resources", "internal",
         "Annual leave 15 working days. Sick leave per BCEA cycle. Leave requests require manager approval 5 working days ahead. "
         "Year-end shutdown 24 December 2026 to 2 January 2027."),
        ("Demo Q3 Credit Control Summary", "report", "Finance and Administration", "confidential",
         "Debtors book ZAR 7 850 000 (demo). 31-60 days: ZAR 1 120 000. Over 90 days: ZAR 640 000 across 4 customers. "
         "Recommended: escalate three accounts to formal letters of demand by 20 January 2027."),
    ]
    for ti, ty, dp, cl, ct in docs:
        db.add(BusinessDocument(title=ti, doc_type=ty, department=dp, classification=cl, content=ct))

    for key, name, cron in [("daily_briefing", "Daily Executive Briefing", "0 6 * * 1-5"),
                            ("weekly_report", "Weekly Management Report", "0 7 * * 1"),
                            ("supplier_monitor", "Supplier Monitoring", "0 8 * * *"),
                            ("document_processing", "Document Processing", "*/15 * * * *"),
                            ("inventory_alerts", "Inventory Alerts", "0 5 * * *")]:
        db.add(AutomationJob(key=key, name=name, schedule_cron=cron))
    db.commit()
