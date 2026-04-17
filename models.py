"""
JAD PRINTING SHOP - Database Models
SQLAlchemy ORM models for all business entities.
"""

from sqlalchemy import (
    Column, Integer, String, Float, Boolean, DateTime, Text,
    ForeignKey, Date
)
from sqlalchemy.orm import relationship, declarative_base
from datetime import datetime

Base = declarative_base()


# ─── Customers ───────────────────────────────────────────────────────────────

class Customer(Base):
    __tablename__ = 'customers'

    id = Column(Integer, primary_key=True)
    name = Column(String(200), nullable=False)
    phone = Column(String(20))
    email = Column(String(200))
    address = Column(Text)
    gcash_number = Column(String(20))
    notes = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)

    orders = relationship('Order', back_populates='customer')
    quotations = relationship('Quotation', back_populates='customer')

    def __repr__(self):
        return f"<Customer {self.name}>"


# ─── Products & Services ────────────────────────────────────────────────────

class Product(Base):
    __tablename__ = 'products'

    id = Column(Integer, primary_key=True)
    name = Column(String(200), nullable=False)
    category = Column(String(100))
    description = Column(Text)
    is_active = Column(Boolean, default=True)

    def __repr__(self):
        return f"<Product {self.name}>"


class PrintingMethod(Base):
    __tablename__ = 'printing_methods'

    id = Column(Integer, primary_key=True)
    name = Column(String(100), nullable=False)
    description = Column(Text)
    is_active = Column(Boolean, default=True)

    def __repr__(self):
        return f"<PrintingMethod {self.name}>"


# ─── Orders ─────────────────────────────────────────────────────────────────

class Order(Base):
    __tablename__ = 'orders'

    id = Column(Integer, primary_key=True)
    order_number = Column(String(20), unique=True, nullable=False)
    customer_id = Column(Integer, ForeignKey('customers.id'))
    status = Column(String(50), default='Received')
    priority = Column(String(20), default='Normal')
    payment_method = Column(String(20))
    payment_status = Column(String(20), default='Unpaid')
    total_amount = Column(Float, default=0.0)
    amount_paid = Column(Float, default=0.0)
    discount = Column(Float, default=0.0)
    notes = Column(Text)
    design_file = Column(String(500))
    proof_file = Column(String(500))
    proof_approved = Column(Boolean, default=False)
    is_rush = Column(Boolean, default=False)
    rush_fee = Column(Float, default=0.0)
    design_premium = Column(Float, default=0.0)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    completed_at = Column(DateTime)
    due_date = Column(Date)

    customer = relationship('Customer', back_populates='orders')
    items = relationship('OrderItem', back_populates='order', cascade='all, delete-orphan')
    production_stages = relationship('ProductionStage', back_populates='order', cascade='all, delete-orphan')
    inventory_transactions = relationship('InventoryTransaction', back_populates='order')
    notifications = relationship('Notification', back_populates='order')

    @property
    def balance(self):
        return (self.total_amount or 0) - (self.amount_paid or 0)

    def __repr__(self):
        return f"<Order {self.order_number}>"


class OrderItem(Base):
    __tablename__ = 'order_items'

    id = Column(Integer, primary_key=True)
    order_id = Column(Integer, ForeignKey('orders.id'))
    product_id = Column(Integer, ForeignKey('products.id'))
    printing_method_id = Column(Integer, ForeignKey('printing_methods.id'))
    inventory_item_id = Column(Integer, ForeignKey('inventory_items.id'), nullable=True)
    description = Column(Text)
    quantity = Column(Integer, default=1)
    unit_price = Column(Float, default=0.0)
    subtotal = Column(Float, default=0.0)
    notes = Column(Text)

    order = relationship('Order', back_populates='items')
    product = relationship('Product')
    printing_method = relationship('PrintingMethod')
    inventory_item = relationship('InventoryItem')


# ─── Quotations ─────────────────────────────────────────────────────────────

class Quotation(Base):
    __tablename__ = 'quotations'

    id = Column(Integer, primary_key=True)
    quote_number = Column(String(20), unique=True, nullable=False)
    customer_id = Column(Integer, ForeignKey('customers.id'))
    status = Column(String(20), default='Draft')
    valid_until = Column(Date)
    total_amount = Column(Float, default=0.0)
    notes = Column(Text)
    is_rush = Column(Boolean, default=False)
    design_premium = Column(Float, default=0.0)
    bulk_discount = Column(Float, default=0.0)
    created_at = Column(DateTime, default=datetime.utcnow)

    customer = relationship('Customer', back_populates='quotations')
    items = relationship('QuotationItem', back_populates='quotation', cascade='all, delete-orphan')

    def __repr__(self):
        return f"<Quotation {self.quote_number}>"


class QuotationItem(Base):
    __tablename__ = 'quotation_items'

    id = Column(Integer, primary_key=True)
    quotation_id = Column(Integer, ForeignKey('quotations.id'))
    description = Column(Text, nullable=False)
    quantity = Column(Integer, default=1)
    unit_price = Column(Float, default=0.0)
    subtotal = Column(Float, default=0.0)
    notes = Column(Text)

    quotation = relationship('Quotation', back_populates='items')


# ─── Inventory ───────────────────────────────────────────────────────────────

class InventoryItem(Base):
    __tablename__ = 'inventory_items'

    id = Column(Integer, primary_key=True)
    name = Column(String(200), nullable=False)
    category = Column(String(100))
    sku = Column(String(50))
    unit = Column(String(50))  # pcs, rolls, ml, sheets, meters
    quantity = Column(Float, default=0.0)
    reorder_level = Column(Float, default=0.0)
    cost_per_unit = Column(Float, default=0.0)
    supplier = Column(String(200))
    notes = Column(Text)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    transactions = relationship('InventoryTransaction', back_populates='item')

    @property
    def is_low_stock(self):
        return self.quantity <= self.reorder_level

    def __repr__(self):
        return f"<InventoryItem {self.name}: {self.quantity} {self.unit}>"


class InventoryTransaction(Base):
    __tablename__ = 'inventory_transactions'

    id = Column(Integer, primary_key=True)
    inventory_item_id = Column(Integer, ForeignKey('inventory_items.id'))
    transaction_type = Column(String(10))  # IN or OUT
    quantity = Column(Float)
    order_id = Column(Integer, ForeignKey('orders.id'), nullable=True)
    notes = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)

    item = relationship('InventoryItem', back_populates='transactions')
    order = relationship('Order', back_populates='inventory_transactions')


# ─── Production Tracking ────────────────────────────────────────────────────

class ProductionStage(Base):
    __tablename__ = 'production_stages'

    id = Column(Integer, primary_key=True)
    order_id = Column(Integer, ForeignKey('orders.id'))
    stage = Column(String(50), nullable=False)
    started_at = Column(DateTime, default=datetime.utcnow)
    completed_at = Column(DateTime)
    notes = Column(Text)

    order = relationship('Order', back_populates='production_stages')


# ─── Notifications ──────────────────────────────────────────────────────────

class Notification(Base):
    __tablename__ = 'notifications'

    id = Column(Integer, primary_key=True)
    order_id = Column(Integer, ForeignKey('orders.id'), nullable=True)
    customer_id = Column(Integer, ForeignKey('customers.id'), nullable=True)
    notification_type = Column(String(10))  # email or sms
    subject = Column(String(200))
    message = Column(Text)
    sent_at = Column(DateTime, default=datetime.utcnow)
    status = Column(String(20), default='Pending')

    order = relationship('Order', back_populates='notifications')
    customer = relationship('Customer')


# ─── Constants ───────────────────────────────────────────────────────────────

ORDER_STATUSES = [
    'Received', 'Design Proof', 'Production',
    'Finishing/QC', 'Ready for Pickup', 'Completed', 'Cancelled'
]

PAYMENT_STATUSES = ['Unpaid', 'Partially Paid', 'Fully Paid']
PAYMENT_METHODS = ['Cash', 'GCash']
QUOTE_STATUSES = ['Draft', 'Sent', 'Accepted', 'Declined', 'Expired']
