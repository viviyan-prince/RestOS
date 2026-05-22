from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()

def init_db(app):
    db.create_all()
    from models import MenuItem
    if MenuItem.query.count() == 0:
        seed()

def seed():
    from models import MenuItem
    items = [
        MenuItem(name="Masala Dosa", price=80, category="South Indian", description="Crispy dosa with potato masala", prep_time=12),
        MenuItem(name="Idli Sambar", price=60, category="South Indian", description="Soft idli with sambar", prep_time=8),
        MenuItem(name="Uttapam", price=90, category="South Indian", description="Thick rice pancake with toppings", prep_time=10),
        MenuItem(name="Butter Chicken", price=280, category="North Indian", description="Chicken in rich tomato gravy", prep_time=22),
        MenuItem(name="Paneer Butter Masala", price=240, category="North Indian", description="Cottage cheese in creamy sauce", prep_time=20),
        MenuItem(name="Dal Tadka", price=160, category="North Indian", description="Yellow lentils with spices", prep_time=18),
        MenuItem(name="Veg Biryani", price=200, category="Rice", description="Fragrant basmati with vegetables", prep_time=28),
        MenuItem(name="Chicken Biryani", price=280, category="Rice", description="Dum style chicken biryani", prep_time=30),
        MenuItem(name="Margherita Pizza", price=220, category="Pizza", description="Classic tomato mozzarella", prep_time=20),
        MenuItem(name="Veg Burger", price=120, category="Snacks", description="Crispy patty with veggies", prep_time=8),
        MenuItem(name="French Fries", price=90, category="Snacks", description="Golden crispy fries", prep_time=6),
        MenuItem(name="Mango Lassi", price=80, category="Beverages", description="Chilled mango yogurt drink", prep_time=3),
        MenuItem(name="Cold Coffee", price=100, category="Beverages", description="Blended iced coffee", prep_time=4),
        MenuItem(name="Gulab Jamun", price=70, category="Desserts", description="Dumplings in sugar syrup", prep_time=5),
    ]
    db.session.add_all(items)
    db.session.commit()
