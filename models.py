from database import db
from datetime import datetime

class MenuItem(db.Model):
    __tablename__ = "menu_items"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    price = db.Column(db.Float, nullable=False)
    category = db.Column(db.String(50), nullable=False)
    description = db.Column(db.String(255), default="")
    prep_time = db.Column(db.Integer, default=10)
    available = db.Column(db.Boolean, default=True)

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "price": self.price,
            "category": self.category,
            "description": self.description,
            "prep_time": self.prep_time,
            "available": self.available
        }

class Order(db.Model):
    __tablename__ = "orders"
    id = db.Column(db.Integer, primary_key=True)
    customer_name = db.Column(db.String(100), nullable=False)
    table_number = db.Column(db.String(10))
    status = db.Column(db.String(20), default="pending")
    subtotal = db.Column(db.Float, default=0)
    gst = db.Column(db.Float, default=0)
    total = db.Column(db.Float, default=0)
    estimated_minutes = db.Column(db.Integer, default=15)
    timer_mode = db.Column(db.String(10), default="auto")
    estimated_ready_at = db.Column(db.DateTime)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    items = db.relationship("OrderItem", backref="order", lazy=True)

    def to_dict(self, include_items=False):
        d = {
            "id": self.id,
            "customer_name": self.customer_name,
            "table_number": self.table_number,
            "status": self.status,
            "subtotal": self.subtotal,
            "gst": self.gst,
            "total": self.total,
            "estimated_minutes": self.estimated_minutes,
            "timer_mode": self.timer_mode,
            "estimated_ready_at": self.estimated_ready_at.isoformat() if self.estimated_ready_at else None,
            "created_at": self.created_at.isoformat()
        }
        if include_items:
            d["items"] = [i.to_dict() for i in self.items]
        return d

class OrderItem(db.Model):
    __tablename__ = "order_items"
    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey("orders.id"), nullable=False)
    menu_item_id = db.Column(db.Integer, db.ForeignKey("menu_items.id"), nullable=False)
    quantity = db.Column(db.Integer, nullable=False)
    unit_price = db.Column(db.Float, nullable=False)
    line_total = db.Column(db.Float, nullable=False)

    def to_dict(self):
        item = MenuItem.query.get(self.menu_item_id)
        return {
            "menu_item_id": self.menu_item_id,
            "name": item.name if item else "deleted",
            "quantity": self.quantity,
            "unit_price": self.unit_price,
            "line_total": self.line_total
        }
