from app import db
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime
import uuid

class User(db.Model):
    __tablename__ = 'users'
    
    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    name = db.Column(db.String(100), nullable=False)
    role = db.Column(db.Enum('admin', 'manager', name='user_roles'), default='manager', nullable=False)
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    
    restaurant = db.relationship('Restaurant', backref='manager', uselist=False, cascade='all, delete-orphan')
    
    __table_args__ = (
        db.Index('idx_user_email', 'email'),
        db.Index('idx_user_role', 'role'),
        db.Index('idx_user_active', 'is_active'),
        {'mysql_engine': 'InnoDB', 'mysql_charset': 'utf8mb4'}
    )
    
    def set_password(self, password):
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        return check_password_hash(self.password_hash, password)
    
    def to_dict(self):
        return {
            'id': self.id,
            'email': self.email,
            'name': self.name,
            'role': self.role,
            'is_active': self.is_active,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'restaurant': self.restaurant.to_dict() if self.restaurant else None
        }

class Restaurant(db.Model):
    __tablename__ = 'restaurants'
    
    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    name = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text)
    phone_number = db.Column(db.String(20))
    website = db.Column(db.String(255))
    slug = db.Column(db.String(200), unique=True, nullable=False, index=True)
    logo_url = db.Column(db.String(500))
    address = db.Column(db.Text)
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    
    manager_id = db.Column(db.String(36), db.ForeignKey('users.id', ondelete='SET NULL'), nullable=True, index=True)
    categories = db.relationship('MenuCategory', backref='restaurant', lazy=True, cascade='all, delete-orphan')
    
    __table_args__ = (
        db.Index('idx_restaurant_slug', 'slug'),
        db.Index('idx_restaurant_manager', 'manager_id'),
        db.Index('idx_restaurant_active', 'is_active'),
        {'mysql_engine': 'InnoDB', 'mysql_charset': 'utf8mb4'}
    )
    
    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'description': self.description,
            'phone_number': self.phone_number,
            'website': self.website,
            'slug': self.slug,
            'logo_url': self.logo_url,
            'address': self.address,
            'is_active': self.is_active,
            'manager_id': self.manager_id,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
            'categories': [category.to_dict() for category in self.categories] if self.categories else []
        }

class MenuCategory(db.Model):
    __tablename__ = 'menu_categories'
    
    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text)
    order = db.Column(db.Integer, default=0, nullable=False)
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    
    restaurant_id = db.Column(db.String(36), db.ForeignKey('restaurants.id', ondelete='CASCADE'), nullable=False, index=True)
    items = db.relationship('MenuItem', backref='category', lazy=True, cascade='all, delete-orphan')
    
    __table_args__ = (
        db.Index('idx_category_restaurant', 'restaurant_id'),
        db.Index('idx_category_active', 'is_active'),
        db.Index('idx_category_order', 'restaurant_id', 'order'),
        db.UniqueConstraint('restaurant_id', 'name', name='uq_category_restaurant_name'),
        {'mysql_engine': 'InnoDB', 'mysql_charset': 'utf8mb4'}
    )
    
    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'description': self.description,
            'order': self.order,
            'is_active': self.is_active,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'items': [item.to_dict() for item in self.items] if self.items else []
        }

class MenuItem(db.Model):
    __tablename__ = 'menu_items'
    
    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    name = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text)
    price = db.Column(db.Numeric(10, 2), nullable=False)
    image_url = db.Column(db.String(500))
    is_available = db.Column(db.Boolean, default=True, nullable=False, index=True)
    is_popular = db.Column(db.Boolean, default=False, nullable=False, index=True)
    order = db.Column(db.Integer, default=0, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    
    category_id = db.Column(db.String(36), db.ForeignKey('menu_categories.id', ondelete='CASCADE'), nullable=False, index=True)
    
    __table_args__ = (
        db.Index('idx_item_category', 'category_id'),
        db.Index('idx_item_available', 'is_available'),
        db.Index('idx_item_popular', 'is_popular'),
        db.Index('idx_item_order', 'category_id', 'order'),
        {'mysql_engine': 'InnoDB', 'mysql_charset': 'utf8mb4'}
    )
    
    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'description': self.description,
            'price': float(self.price) if self.price else 0.0,
            'image_url': self.image_url,
            'is_available': self.is_available,
            'is_popular': self.is_popular,
            'order': self.order,
            'category_id': self.category_id,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }

class MenuViewAnalytics(db.Model):
    __tablename__ = 'menu_view_analytics'
    
    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    restaurant_id = db.Column(db.String(36), db.ForeignKey('restaurants.id', ondelete='CASCADE'), nullable=False, index=True)
    date = db.Column(db.Date, nullable=False, index=True)
    view_count = db.Column(db.Integer, default=0, nullable=False)
    unique_visitors = db.Column(db.Integer, default=0, nullable=False)
    
    restaurant = db.relationship('Restaurant', backref='analytics')
    
    __table_args__ = (
        db.Index('idx_analytics_restaurant_date', 'restaurant_id', 'date'),
        db.UniqueConstraint('restaurant_id', 'date', name='uq_analytics_restaurant_date'),
        {'mysql_engine': 'InnoDB', 'mysql_charset': 'utf8mb4'}
    )
    
    def to_dict(self):
        return {
            'id': self.id,
            'restaurant_id': self.restaurant_id,
            'date': self.date.isoformat() if self.date else None,
            'view_count': self.view_count,
            'unique_visitors': self.unique_visitors
        }