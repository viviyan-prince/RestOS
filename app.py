from flask import Flask, request, jsonify, render_template
from database import db, init_db
from models import MenuItem, Order, OrderItem
from datetime import datetime, timedelta
from sqlalchemy import func

app = Flask(__name__)
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///restaurant.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
db.init_app(app)

with app.app_context():
    init_db(app)

GST = 0.05

def calc_auto_time(items):
    times = []
    for entry in items:
        mi = MenuItem.query.get(entry["item_id"])
        if mi:
            times.append(mi.prep_time)
    if not times:
        return 15
    return max(times) + (len(times) - 1) * 2

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/customer")
def customer():
    return render_template("customer.html")

@app.route("/restaurant")
def restaurant():
    return render_template("restaurant.html")

@app.route("/api/menu")
def get_menu():
    cat = request.args.get("category")
    q = MenuItem.query.filter_by(available=True)
    if cat:
        q = q.filter_by(category=cat)
    return jsonify([i.to_dict() for i in q.all()])

@app.route("/api/menu", methods=["POST"])
def add_item():
    d = request.json
    item = MenuItem(
        name=d["name"], price=float(d["price"]),
        category=d["category"], description=d.get("description", ""),
        prep_time=int(d.get("prep_time", 10)), available=True
    )
    db.session.add(item)
    db.session.commit()
    return jsonify(item.to_dict()), 201

@app.route("/api/menu/<int:iid>", methods=["PUT"])
def update_item(iid):
    item = MenuItem.query.get_or_404(iid)
    for f in ["name", "price", "category", "description", "prep_time", "available"]:
        if f in request.json:
            setattr(item, f, request.json[f])
    db.session.commit()
    return jsonify(item.to_dict())

@app.route("/api/menu/<int:iid>", methods=["DELETE"])
def delete_item(iid):
    item = MenuItem.query.get_or_404(iid)
    db.session.delete(item)
    db.session.commit()
    return jsonify({"ok": True})

@app.route("/api/categories")
def categories():
    cats = db.session.query(MenuItem.category).distinct().all()
    return jsonify([c[0] for c in cats])

@app.route("/api/orders", methods=["POST"])
def place_order():
    d = request.json
    if not d.get("customer_name") or not d.get("items"):
        return jsonify({"error": "customer_name and items required"}), 400

    timer_mode = d.get("timer_mode", "auto")
    order = Order(
        customer_name=d["customer_name"],
        table_number=d.get("table_number"),
        status="pending",
        timer_mode=timer_mode
    )
    db.session.add(order)
    db.session.flush()

    subtotal = 0
    for entry in d["items"]:
        mi = MenuItem.query.get(entry["item_id"])
        if not mi or not mi.available:
            db.session.rollback()
            return jsonify({"error": f"item {entry['item_id']} unavailable"}), 400
        qty = int(entry.get("quantity", 1))
        lt = mi.price * qty
        subtotal += lt
        db.session.add(OrderItem(
            order_id=order.id, menu_item_id=mi.id,
            quantity=qty, unit_price=mi.price, line_total=lt
        ))

    if timer_mode == "manual" and d.get("manual_minutes"):
        est = int(d["manual_minutes"])
    else:
        est = calc_auto_time(d["items"])

    order.estimated_minutes = est
    order.estimated_ready_at = datetime.utcnow() + timedelta(minutes=est)
    order.subtotal = round(subtotal, 2)
    order.gst = round(subtotal * GST, 2)
    order.total = round(subtotal * (1 + GST), 2)
    db.session.commit()
    return jsonify(order.to_dict(include_items=True)), 201

@app.route("/api/orders")
def get_orders():
    status = request.args.get("status")
    q = Order.query.order_by(Order.created_at.desc())
    if status:
        q = q.filter_by(status=status)
    return jsonify([o.to_dict(include_items=True) for o in q.all()])

@app.route("/api/orders/<int:oid>")
def get_order(oid):
    return jsonify(Order.query.get_or_404(oid).to_dict(include_items=True))

@app.route("/api/orders/<int:oid>/status", methods=["PUT"])
def update_status(oid):
    order = Order.query.get_or_404(oid)
    s = request.json.get("status")
    if s not in ["pending", "preparing", "ready", "delivered", "cancelled"]:
        return jsonify({"error": "invalid status"}), 400
    order.status = s
    db.session.commit()
    return jsonify(order.to_dict())

@app.route("/api/orders/<int:oid>/timer", methods=["PUT"])
def update_timer(oid):
    order = Order.query.get_or_404(oid)
    minutes = int(request.json.get("minutes", 15))
    order.estimated_minutes = minutes
    order.timer_mode = request.json.get("mode", "manual")
    order.estimated_ready_at = datetime.utcnow() + timedelta(minutes=minutes)
    db.session.commit()
    return jsonify(order.to_dict())

@app.route("/api/orders/<int:oid>/invoice")
def invoice(oid):
    order = Order.query.get_or_404(oid)
    items = OrderItem.query.filter_by(order_id=order.id).all()
    return jsonify({
        "invoice_no": f"INV-{order.id:05d}",
        "date": order.created_at.strftime("%d %b %Y, %I:%M %p"),
        "customer": order.customer_name,
        "table": order.table_number,
        "items": [{"name": MenuItem.query.get(i.menu_item_id).name, "qty": i.quantity, "unit_price": i.unit_price, "line_total": i.line_total} for i in items],
        "subtotal": order.subtotal,
        "gst": order.gst,
        "gst_rate": "5%",
        "total": order.total,
        "status": order.status,
        "estimated_minutes": order.estimated_minutes,
        "timer_mode": order.timer_mode
    })

@app.route("/api/analytics/summary")
def summary():
    from datetime import date
    today = date.today()
    total_orders = Order.query.count()
    today_orders = Order.query.filter(func.date(Order.created_at) == today).count()
    total_rev = db.session.query(func.sum(Order.total)).filter(Order.status != "cancelled").scalar() or 0
    daily_rev = db.session.query(func.sum(Order.total)).filter(func.date(Order.created_at) == today, Order.status != "cancelled").scalar() or 0
    top = db.session.query(MenuItem.name, func.sum(OrderItem.quantity).label("qty"), func.sum(OrderItem.line_total).label("rev")).join(MenuItem, OrderItem.menu_item_id == MenuItem.id).group_by(MenuItem.id).order_by(func.sum(OrderItem.quantity).desc()).limit(5).all()
    return jsonify({
        "total_orders": total_orders,
        "today_orders": today_orders,
        "total_revenue": round(float(total_rev), 2),
        "daily_revenue": round(float(daily_rev), 2),
        "top_items": [{"name": r.name, "qty": int(r.qty), "revenue": round(float(r.rev), 2)} for r in top]
    })

@app.route("/api/analytics/daily")
def daily():
    rows = db.session.query(
        func.date(Order.created_at).label("day"),
        func.count(Order.id).label("orders"),
        func.sum(Order.total).label("revenue")
    ).filter(Order.status != "cancelled").group_by(func.date(Order.created_at)).order_by(func.date(Order.created_at).desc()).limit(30).all()
    return jsonify([{"date": r.day, "orders": r.orders, "revenue": round(float(r.revenue), 2)} for r in rows])

if __name__ == "__main__":
    app.run(debug=True)
