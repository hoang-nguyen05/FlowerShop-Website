from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime
from . import db

# Association table for many-to-many relationship between Order and Product
order_items = db.Table('order_items',
    db.Column('order_id', db.Integer, db.ForeignKey('order.id'), primary_key=True),
    db.Column('product_id', db.Integer, db.ForeignKey('product.id'), primary_key=True),
    db.Column('quantity', db.Integer, nullable=False, default=1)
)

class User(UserMixin, db.Model):
    __tablename__ = 'user'
    
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(120), nullable=False)
    first_name = db.Column(db.String(50), nullable=False)
    last_name = db.Column(db.String(50), nullable=False)
    phone = db.Column(db.String(20))
    address = db.Column(db.Text)
    date_registered = db.Column(db.DateTime, default=datetime.utcnow)
    last_login = db.Column(db.DateTime)
    is_admin = db.Column(db.Boolean, default=False)  # True for admin users
    is_active = db.Column(db.Boolean, default=True)
    email_verified = db.Column(db.Boolean, default=False)
    avatar_url = db.Column(db.String(200))  # User avatar
    bio = db.Column(db.Text)  # User biography
    created_by = db.Column(db.Integer, db.ForeignKey('user.id'))  # Track who created this user
    
    # Relationships
    orders = db.relationship('Order', backref='customer', lazy=True, foreign_keys='Order.user_id', overlaps="customer_orders")
    reviews = db.relationship('Review', backref='author', lazy=True)
    
    def set_password(self, password):
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        return check_password_hash(self.password_hash, password)
    
    def __repr__(self):
        return f'<User {self.username}>'

class Category(db.Model):
    __tablename__ = 'category'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), unique=True, nullable=False)
    description = db.Column(db.Text)
    image_url = db.Column(db.String(200))  # Path to category image
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    parent_id = db.Column(db.Integer, db.ForeignKey('category.id'), nullable=True)  # For hierarchical categories
    sort_order = db.Column(db.Integer, default=0)  # For manual ordering
    is_active = db.Column(db.Boolean, default=True)
    seo_description = db.Column(db.Text)  # SEO description
    meta_keywords = db.Column(db.Text)  # Meta keywords
    created_by = db.Column(db.Integer, db.ForeignKey('user.id'))  # Track creator
    updated_by = db.Column(db.Integer, db.ForeignKey('user.id'))  # Track last updater
    
    # Self-referential relationship for parent-child categories
    children = db.relationship('Category', backref=db.backref('parent', remote_side=[id]), lazy='dynamic')
    
    # Relationship
    products = db.relationship('Product', backref='category_obj', lazy=True)
    
    def __repr__(self):
        return f'<Category {self.name}>'

class Product(db.Model):
    __tablename__ = 'product'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text)
    price = db.Column(db.Float, nullable=False)
    stock_quantity = db.Column(db.Integer, default=0)
    image_url = db.Column(db.String(200))  # Path to product image
    category_id = db.Column(db.Integer, db.ForeignKey('category.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    is_active = db.Column(db.Boolean, default=True)
    discount_percent = db.Column(db.Float, default=0.0)  # Discount percentage
    sku = db.Column(db.String(50), unique=True)  # Stock keeping unit
    weight = db.Column(db.Float)  # Product weight in kg
    dimensions = db.Column(db.String(50))  # Product dimensions
    seo_description = db.Column(db.Text)  # SEO description
    meta_keywords = db.Column(db.Text)  # Meta keywords
    featured = db.Column(db.Boolean, default=False)  # Featured product
    created_by = db.Column(db.Integer, db.ForeignKey('user.id'))  # Track creator
    updated_by = db.Column(db.Integer, db.ForeignKey('user.id'))  # Track last updater
    
    # Relationships
    reviews = db.relationship('Review', backref='product', lazy=True)
    orders = db.relationship('Order', secondary=order_items, back_populates='products')
    
    @property
    def discounted_price(self):
        """Calculate the price after applying discount"""
        return self.price * (1 - self.discount_percent / 100)
    
    def __repr__(self):
        return f'<Product {self.name}>'

class Order(db.Model):
    __tablename__ = 'order'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    order_date = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    total_amount = db.Column(db.Float, nullable=False)
    status = db.Column(db.String(20), default='pending')  # pending, confirmed, shipped, delivered, cancelled
    shipping_address = db.Column(db.Text)
    notes = db.Column(db.Text)
    tracking_number = db.Column(db.String(50))  # Shipping tracking number
    shipped_date = db.Column(db.DateTime)
    delivered_date = db.Column(db.DateTime)
    cancelled_date = db.Column(db.DateTime)
    cancellation_reason = db.Column(db.Text)
    payment_status = db.Column(db.String(20), default='pending')  # pending, paid, refunded, failed
    payment_method = db.Column(db.String(50))  # Payment method used
    created_by = db.Column(db.Integer, db.ForeignKey('user.id'))  # Track creator
    updated_by = db.Column(db.Integer, db.ForeignKey('user.id'))  # Track last updater
    
    # Relationships
    products = db.relationship('Product', secondary=order_items, back_populates='orders')
    items = db.relationship('OrderItem', backref='order_ref', lazy=True, cascade='all, delete-orphan')
    # Explicit relationship to User (customer)
    user = db.relationship('User', foreign_keys=[user_id], backref='customer_orders', overlaps="customer,orders")
    
    def __repr__(self):
        return f'<Order {self.id} - {self.status}>'

class OrderItem(db.Model):
    __tablename__ = 'order_item'
    
    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey('order.id'), nullable=False)
    product_id = db.Column(db.Integer, db.ForeignKey('product.id'), nullable=False)
    quantity = db.Column(db.Integer, nullable=False)
    price = db.Column(db.Float, nullable=False)  # Price at time of purchase
    
    def __repr__(self):
        return f'<OrderItem {self.id}>'

class Review(db.Model):
    __tablename__ = 'review'
    
    id = db.Column(db.Integer, primary_key=True)
    product_id = db.Column(db.Integer, db.ForeignKey('product.id'), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    rating = db.Column(db.Integer, nullable=False)  # 1-5 stars
    comment = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    is_approved = db.Column(db.Boolean, default=False)  # For admin approval
    
    def __repr__(self):
        return f'<Review {self.id}>'

class AuditTrail(db.Model):
    """Audit trail for tracking all data changes"""
    __tablename__ = 'audit_trail'
    
    id = db.Column(db.Integer, primary_key=True)
    table_name = db.Column(db.String(50), nullable=False)
    record_id = db.Column(db.Integer, nullable=False)
    action = db.Column(db.String(20), nullable=False)  # INSERT, UPDATE, DELETE
    old_values = db.Column(db.Text)  # JSON string of old values
    new_values = db.Column(db.Text)  # JSON string of new values
    changed_by = db.Column(db.Integer, db.ForeignKey('user.id'))
    changed_at = db.Column(db.DateTime, default=datetime.utcnow)
    ip_address = db.Column(db.String(45))  # Supports IPv6
    
    # Relationship
    user = db.relationship('User', foreign_keys=[changed_by], backref='audit_logs')
    
    def __repr__(self):
        return f'<AuditTrail {self.table_name}:{self.record_id} {self.action}>'

# Create indexes for better performance
def create_indexes():
    """Create database indexes for better performance"""
    with db.engine.connect() as conn:
        # Index for user email
        try:
            conn.execute(db.text("CREATE INDEX IF NOT EXISTS idx_user_email ON user(email);"))
            conn.execute(db.text("CREATE INDEX IF NOT EXISTS idx_product_category ON product(category_id);"))
            conn.execute(db.text("CREATE INDEX IF NOT EXISTS idx_order_user ON `order`(user_id);"))
            conn.execute(db.text("CREATE INDEX IF NOT EXISTS idx_order_status ON `order`(status);"))
            conn.execute(db.text("CREATE INDEX IF NOT EXISTS idx_review_product ON review(product_id);"))
            conn.commit()
        except Exception as e:
            print(f"Error creating indexes: {e}")