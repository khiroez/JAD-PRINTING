"""
JAD PRINTING SHOP - Database Connection & CRUD Helpers
Handles database initialization, session management, and seed data.
"""

import os
from contextlib import contextmanager
from datetime import datetime

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, joinedload

from models import (
    Base, Customer, Product, PrintingMethod, Order, OrderItem,
    Quotation, QuotationItem, InventoryItem, InventoryTransaction,
    ProductionStage, Notification
)

# Define base data directory (use environment variable for Render deployment)
DATA_DIR = os.getenv("DATA_DIR", os.path.dirname(os.path.abspath(__file__)))

# Database path - single SQLite file
DB_PATH = os.path.join(DATA_DIR, 'jad_printing.db')
DATABASE_URL = f"sqlite:///{DB_PATH}"

engine = create_engine(DATABASE_URL, echo=False, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)


@contextmanager
def get_session():
    """Context manager for database sessions with auto-commit/rollback."""
    session = SessionLocal()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.expunge_all()
        session.close()


def init_db():
    """Create all tables and seed initial data if empty."""
    Base.metadata.create_all(engine)
    # Create uploads directory
    os.makedirs(os.path.join(DATA_DIR, 'uploads', 'designs'), exist_ok=True)
    os.makedirs(os.path.join(DATA_DIR, 'uploads', 'proofs'), exist_ok=True)

    # Migration: add inventory_item_id column if missing
    try:
        with engine.connect() as conn:
            from sqlalchemy import text
            conn.execute(text("ALTER TABLE order_items ADD COLUMN inventory_item_id INTEGER REFERENCES inventory_items(id)"))
            conn.commit()
    except Exception:
        pass  # Column already exists

    with get_session() as session:
        if session.query(Product).count() == 0:
            seed_data(session)


def seed_data(session):
    """Pre-populate database with JAD PRINTING SHOP products, methods, and inventory."""

    # ── Products / Services ──
    products = [
        Product(name="T-shirt Printing", category="Apparel", description="Custom printed t-shirts"),
        Product(name="ID Lanyards", category="ID & Cards", description="Custom ID lanyards"),
        Product(name="PVC ID Cards", category="ID & Cards", description="Printed PVC identification cards"),
        Product(name="Business Cards", category="Cards & Stationery", description="Custom business cards"),
        Product(name="Invitations", category="Cards & Stationery", description="Wedding, birthday, event invitations"),
        Product(name="Souvenirs & Giveaways", category="Souvenirs", description="Custom souvenirs and promotional items"),
        Product(name="Photo Printing", category="Photo & Imaging", description="Photo printing on various paper types"),
        Product(name="Stickers", category="Stickers & Labels", description="Custom stickers and labels"),
        Product(name="Flyers & Brochures", category="Marketing Materials", description="Marketing flyers and brochures"),
        Product(name="Tarpaulins", category="Large Format", description="Tarpaulin banners (e.g. 2ft x 3ft with eyelet)"),
        Product(name="Graphic Design & Layout", category="Design Services", description="Custom graphic design and layout services"),
        Product(name="Image Restoration", category="Design Services", description="Old photo restoration and enhancement"),
        Product(name="Lamination", category="Finishing Services", description="Document and photo lamination"),
        Product(name="Document Printing & Scanning", category="Document Services", description="General printing and scanning services"),
    ]
    session.add_all(products)

    # ── Printing Methods ──
    methods = [
        PrintingMethod(name="Screen Printing", description="Traditional screen printing for bulk orders"),
        PrintingMethod(name="Sublimation", description="Dye sublimation for full-color prints"),
        PrintingMethod(name="Heat Press", description="Heat transfer printing"),
        PrintingMethod(name="Embroidery", description="Machine embroidery for garments"),
        PrintingMethod(name="Digital Printing", description="Direct digital printing"),
        PrintingMethod(name="Others", description="Other printing methods"),
    ]
    session.add_all(methods)

    # ── Inventory Items ──
    inventory = [
        # T-shirt blanks
        InventoryItem(name="T-shirt Blank - White (S)", category="T-shirt Blanks", unit="pcs", quantity=20, reorder_level=10, cost_per_unit=85),
        InventoryItem(name="T-shirt Blank - White (M)", category="T-shirt Blanks", unit="pcs", quantity=25, reorder_level=10, cost_per_unit=90),
        InventoryItem(name="T-shirt Blank - White (L)", category="T-shirt Blanks", unit="pcs", quantity=25, reorder_level=10, cost_per_unit=95),
        InventoryItem(name="T-shirt Blank - White (XL)", category="T-shirt Blanks", unit="pcs", quantity=15, reorder_level=10, cost_per_unit=100),
        InventoryItem(name="T-shirt Blank - Black (S)", category="T-shirt Blanks", unit="pcs", quantity=15, reorder_level=10, cost_per_unit=90),
        InventoryItem(name="T-shirt Blank - Black (M)", category="T-shirt Blanks", unit="pcs", quantity=20, reorder_level=10, cost_per_unit=95),
        InventoryItem(name="T-shirt Blank - Black (L)", category="T-shirt Blanks", unit="pcs", quantity=20, reorder_level=10, cost_per_unit=100),
        InventoryItem(name="T-shirt Blank - Black (XL)", category="T-shirt Blanks", unit="pcs", quantity=10, reorder_level=10, cost_per_unit=105),
        # Large format
        InventoryItem(name="Tarpaulin Roll 5ft", category="Large Format", unit="meters", quantity=50, reorder_level=15, cost_per_unit=35),
        # Inks
        InventoryItem(name="Sublimation Ink - Cyan", category="Inks", unit="ml", quantity=500, reorder_level=100, cost_per_unit=0.8),
        InventoryItem(name="Sublimation Ink - Magenta", category="Inks", unit="ml", quantity=500, reorder_level=100, cost_per_unit=0.8),
        InventoryItem(name="Sublimation Ink - Yellow", category="Inks", unit="ml", quantity=500, reorder_level=100, cost_per_unit=0.8),
        InventoryItem(name="Sublimation Ink - Black", category="Inks", unit="ml", quantity=500, reorder_level=100, cost_per_unit=0.8),
        InventoryItem(name="Screen Printing Ink - White", category="Inks", unit="liters", quantity=5, reorder_level=2, cost_per_unit=350),
        InventoryItem(name="Screen Printing Ink - Black", category="Inks", unit="liters", quantity=5, reorder_level=2, cost_per_unit=350),
        # Papers
        InventoryItem(name="Photo Paper RC Satin 250gsm (QUAFF)", category="Papers", unit="sheets", quantity=200, reorder_level=50, cost_per_unit=8),
        InventoryItem(name="Heat Transfer Paper A4", category="Papers", unit="sheets", quantity=100, reorder_level=30, cost_per_unit=12),
        InventoryItem(name="Sticker Paper A4 - Glossy", category="Papers", unit="sheets", quantity=150, reorder_level=50, cost_per_unit=10),
        InventoryItem(name="Sticker Paper A4 - Matte", category="Papers", unit="sheets", quantity=100, reorder_level=30, cost_per_unit=10),
        InventoryItem(name="A4 Bond Paper", category="Papers", unit="ream", quantity=10, reorder_level=3, cost_per_unit=180),
        # Cards & Lanyards
        InventoryItem(name="PVC Card Blank", category="Cards & Lanyards", unit="pcs", quantity=100, reorder_level=30, cost_per_unit=15),
        InventoryItem(name="Lanyard Blank - Blue", category="Cards & Lanyards", unit="pcs", quantity=50, reorder_level=20, cost_per_unit=25),
        InventoryItem(name="Lanyard Blank - Black", category="Cards & Lanyards", unit="pcs", quantity=50, reorder_level=20, cost_per_unit=25),
        # Finishing
        InventoryItem(name="Lamination Film A4", category="Finishing", unit="pcs", quantity=200, reorder_level=50, cost_per_unit=5),
        InventoryItem(name="Eyelet / Grommet", category="Finishing", unit="pcs", quantity=500, reorder_level=100, cost_per_unit=1.5),
        InventoryItem(name="Embroidery Thread - Assorted", category="Embroidery", unit="spools", quantity=20, reorder_level=5, cost_per_unit=45),
    ]
    session.add_all(inventory)
    session.flush()


# ═══════════════════════════════════════════════════════════════════════════
# CRUD HELPERS
# ═══════════════════════════════════════════════════════════════════════════

def generate_order_number(session):
    """Generate next order number: JAD-YYMM-XXXX"""
    now = datetime.now()
    prefix = f"JAD-{now.strftime('%y%m')}-"
    last = session.query(Order).filter(
        Order.order_number.like(f"{prefix}%")
    ).order_by(Order.id.desc()).first()
    if last:
        num = int(last.order_number.split('-')[-1]) + 1
    else:
        num = 1
    return f"{prefix}{num:04d}"


def generate_quote_number(session):
    """Generate next quotation number: QT-YYMM-XXXX"""
    now = datetime.now()
    prefix = f"QT-{now.strftime('%y%m')}-"
    last = session.query(Quotation).filter(
        Quotation.quote_number.like(f"{prefix}%")
    ).order_by(Quotation.id.desc()).first()
    if last:
        num = int(last.quote_number.split('-')[-1]) + 1
    else:
        num = 1
    return f"{prefix}{num:04d}"


# ── Customer CRUD ──

def get_all_customers(session):
    return session.query(Customer).order_by(Customer.name).all()

def get_customer(session, customer_id):
    return session.query(Customer).get(customer_id)

def create_customer(session, **kwargs):
    c = Customer(**kwargs)
    session.add(c)
    session.flush()
    return c

def update_customer(session, customer_id, **kwargs):
    c = session.query(Customer).get(customer_id)
    if c:
        for k, v in kwargs.items():
            setattr(c, k, v)
        session.flush()
    return c


# ── Product / Method queries ──

def get_all_products(session, active_only=True):
    q = session.query(Product)
    if active_only:
        q = q.filter(Product.is_active == True)
    return q.order_by(Product.name).all()

def get_all_methods(session, active_only=True):
    q = session.query(PrintingMethod)
    if active_only:
        q = q.filter(PrintingMethod.is_active == True)
    return q.order_by(PrintingMethod.name).all()


# ── Order CRUD ──

def get_orders(session, status=None, customer_id=None, limit=None):
    q = session.query(Order).options(
        joinedload(Order.customer),
        joinedload(Order.items).joinedload(OrderItem.product)
    )
    if status:
        q = q.filter(Order.status == status)
    if customer_id:
        q = q.filter(Order.customer_id == customer_id)
    q = q.order_by(Order.created_at.desc())
    if limit:
        q = q.limit(limit)
    return q.all()

def get_order(session, order_id):
    return session.query(Order).options(
        joinedload(Order.customer),
        joinedload(Order.items).joinedload(OrderItem.product),
        joinedload(Order.items).joinedload(OrderItem.printing_method),
        joinedload(Order.production_stages),
    ).get(order_id)

def create_order(session, customer_id, items_data, **kwargs):
    """Create a new order with line items."""
    order_number = generate_order_number(session)
    order = Order(order_number=order_number, customer_id=customer_id, **kwargs)
    session.add(order)
    session.flush()

    total = 0
    for item_data in items_data:
        subtotal = item_data['quantity'] * item_data['unit_price']
        item = OrderItem(
            order_id=order.id,
            product_id=item_data.get('product_id'),
            printing_method_id=item_data.get('printing_method_id'),
            inventory_item_id=item_data.get('inventory_item_id'),
            description=item_data.get('description', ''),
            quantity=item_data['quantity'],
            unit_price=item_data['unit_price'],
            subtotal=subtotal,
            notes=item_data.get('notes', '')
        )
        session.add(item)
        total += subtotal

    # Add design premium and rush fee to total
    order.total_amount = total + (order.design_premium or 0) + (order.rush_fee or 0) - (order.discount or 0)

    # Create initial production stage
    stage = ProductionStage(order_id=order.id, stage='Received')
    session.add(stage)
    session.flush()
    return order

def update_order_status(session, order_id, new_status, notes=''):
    """Update order status and add production stage."""
    order = session.query(Order).options(
        joinedload(Order.items)
    ).get(order_id)
    if order:
        order.status = new_status
        order.updated_at = datetime.utcnow()
        if new_status == 'Completed':
            order.completed_at = datetime.utcnow()

            # Auto-deduct inventory for items that have inventory_item_id linked
            for item in order.items:
                if item.inventory_item_id:
                    inv_item = session.query(InventoryItem).get(item.inventory_item_id)
                    if inv_item:
                        inv_item.quantity = max(0, inv_item.quantity - item.quantity)
                        txn = InventoryTransaction(
                            inventory_item_id=inv_item.id,
                            transaction_type='OUT',
                            quantity=item.quantity,
                            order_id=order.id,
                            notes=f"Auto-deducted for order {order.order_number}",
                            created_at=datetime.utcnow()
                        )
                        session.add(txn)

        # Complete previous stage
        prev = session.query(ProductionStage).filter(
            ProductionStage.order_id == order_id,
            ProductionStage.completed_at.is_(None)
        ).first()
        if prev:
            prev.completed_at = datetime.utcnow()

        # Add new stage (unless Completed/Cancelled which just close)
        stage = ProductionStage(order_id=order_id, stage=new_status, notes=notes)
        session.add(stage)
        session.flush()
    return order


# ── Quotation CRUD ──

def get_quotations(session, status=None):
    q = session.query(Quotation).options(
        joinedload(Quotation.customer),
        joinedload(Quotation.items)
    )
    if status:
        q = q.filter(Quotation.status == status)
    return q.order_by(Quotation.created_at.desc()).all()

def get_quotation(session, quote_id):
    return session.query(Quotation).options(
        joinedload(Quotation.customer),
        joinedload(Quotation.items)
    ).get(quote_id)

def create_quotation(session, customer_id, items_data, **kwargs):
    quote_number = generate_quote_number(session)
    quote = Quotation(quote_number=quote_number, customer_id=customer_id, **kwargs)
    session.add(quote)
    session.flush()

    total = 0
    for item_data in items_data:
        subtotal = item_data['quantity'] * item_data['unit_price']
        item = QuotationItem(
            quotation_id=quote.id,
            description=item_data['description'],
            quantity=item_data['quantity'],
            unit_price=item_data['unit_price'],
            subtotal=subtotal,
            notes=item_data.get('notes', '')
        )
        session.add(item)
        total += subtotal

    quote.total_amount = total + (quote.design_premium or 0) - (quote.bulk_discount or 0)
    session.flush()
    return quote


# ── Inventory CRUD ──

def get_inventory(session, category=None, low_stock_only=False):
    q = session.query(InventoryItem).filter(InventoryItem.is_active == True)
    if category:
        q = q.filter(InventoryItem.category == category)
    if low_stock_only:
        q = q.filter(InventoryItem.quantity <= InventoryItem.reorder_level)
    return q.order_by(InventoryItem.category, InventoryItem.name).all()

def get_inventory_categories(session):
    return [r[0] for r in session.query(InventoryItem.category).distinct().order_by(InventoryItem.category).all() if r[0]]

def add_inventory_item(session, **kwargs):
    item = InventoryItem(**kwargs)
    session.add(item)
    session.flush()
    return item

def record_stock_transaction(session, item_id, trans_type, qty, order_id=None, notes=''):
    """Record stock IN or OUT and update quantity."""
    item = session.query(InventoryItem).get(item_id)
    if not item:
        return None
    txn = InventoryTransaction(
        inventory_item_id=item_id,
        transaction_type=trans_type,
        quantity=qty,
        order_id=order_id,
        notes=notes
    )
    session.add(txn)
    if trans_type == 'IN':
        item.quantity += qty
    else:
        item.quantity = max(0, item.quantity - qty)
    session.flush()
    return txn

def deduct_inventory_for_order(session, order_id, deductions):
    """Deduct inventory items when order is completed. deductions = [{item_id, qty}]"""
    for d in deductions:
        record_stock_transaction(session, d['item_id'], 'OUT', d['qty'], order_id=order_id,
                                 notes=f"Auto-deducted for order completion")


# ── Notifications ──

def create_notification(session, **kwargs):
    n = Notification(**kwargs)
    session.add(n)
    session.flush()
    return n

def get_notifications(session, limit=50):
    return session.query(Notification).options(
        joinedload(Notification.customer),
        joinedload(Notification.order)
    ).order_by(Notification.sent_at.desc()).limit(limit).all()
