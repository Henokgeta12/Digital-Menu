from flask import Blueprint, request, jsonify, render_template, session, redirect, url_for
from app import db
from app.models import User, Restaurant, MenuCategory, MenuItem, MenuViewAnalytics
from app.utils.auth import admin_required
from datetime import datetime, timedelta

admin_bp = Blueprint('admin', __name__, url_prefix='/admin')

@admin_bp.route('/')
@admin_required
def admin_dashboard():
    """Admin dashboard page"""
    return render_template('admin_dashboard.html')

@admin_bp.route('/api/users', methods=['GET'])
@admin_required
def get_users():
    """Get all users"""
    users = User.query.all()
    return jsonify([user.to_dict() for user in users])

@admin_bp.route('/api/users', methods=['POST'])
@admin_required
def create_user():
    """Create a new user (manager)"""
    data = request.get_json()
    
    if not data or not data.get('email') or not data.get('name'):
        return jsonify({"error": "Email and name are required"}), 400
    
    if User.query.filter_by(email=data['email']).first():
        return jsonify({"error": "User already exists"}), 409
    
    user = User(
        email=data['email'],
        name=data['name'],
        role=data.get('role', 'manager')
    )
    
    # Set default password
    default_password = data.get('password', 'password123')
    user.set_password(default_password)
    
    db.session.add(user)
    db.session.commit()
    
    return jsonify(user.to_dict()), 201

@admin_bp.route('/api/users/<user_id>', methods=['PUT'])
@admin_required
def update_user(user_id):
    """Update a user"""
    user = User.query.get(user_id)
    if not user:
        return jsonify({"error": "User not found"}), 404
    
    data = request.get_json()
    
    if 'name' in data:
        user.name = data['name']
    
    if 'email' in data and data['email'] != user.email:
        if User.query.filter_by(email=data['email']).first():
            return jsonify({"error": "Email already exists"}), 409
        user.email = data['email']
    
    if 'role' in data:
        user.role = data['role']
    
    if 'is_active' in data:
        user.is_active = data['is_active']
    
    if 'password' in data:
        user.set_password(data['password'])
    
    user.updated_at = datetime.utcnow()
    db.session.commit()
    
    return jsonify(user.to_dict())

@admin_bp.route('/api/restaurants', methods=['GET'])
@admin_required
def get_restaurants():
    """Get all restaurants"""
    restaurants = Restaurant.query.all()
    return jsonify([restaurant.to_dict() for restaurant in restaurants])

@admin_bp.route('/api/restaurants', methods=['POST'])
@admin_required
def create_restaurant():
    """Create a new restaurant"""
    data = request.get_json()
    
    if not data or not data.get('name'):
        return jsonify({"error": "Restaurant name is required"}), 400
    
    from app.routes.public import generate_slug
    
    restaurant = Restaurant(
        name=data['name'],
        description=data.get('description'),
        phone_number=data.get('phone_number'),
        website=data.get('website'),
        address=data.get('address'),
        slug=generate_slug(data['name']),
        logo_url=data.get('logo_url')
    )
    
    # Assign manager if provided
    if data.get('manager_id'):
        manager = User.query.get(data['manager_id'])
        if manager and manager.role == 'manager':
            restaurant.manager_id = data['manager_id']
    
    db.session.add(restaurant)
    db.session.commit()
    
    return jsonify(restaurant.to_dict()), 201

@admin_bp.route('/api/restaurants/<restaurant_id>', methods=['PUT'])
@admin_required
def update_restaurant(restaurant_id):
    """Update a restaurant"""
    restaurant = Restaurant.query.get(restaurant_id)
    if not restaurant:
        return jsonify({"error": "Restaurant not found"}), 404
    
    data = request.get_json()
    
    if 'name' in data:
        restaurant.name = data['name']
        from app.routes.public import generate_slug
        restaurant.slug = generate_slug(data['name'])
    
    if 'description' in data:
        restaurant.description = data['description']
    
    if 'phone_number' in data:
        restaurant.phone_number = data['phone_number']
    
    if 'website' in data:
        restaurant.website = data['website']
    
    if 'address' in data:
        restaurant.address = data['address']
    
    if 'logo_url' in data:
        restaurant.logo_url = data['logo_url']
    
    if 'is_active' in data:
        restaurant.is_active = data['is_active']
    
    if 'manager_id' in data:
        if data['manager_id']:
            manager = User.query.get(data['manager_id'])
            if manager and manager.role == 'manager':
                restaurant.manager_id = data['manager_id']
        else:
            restaurant.manager_id = None
    
    restaurant.updated_at = datetime.utcnow()
    db.session.commit()
    
    return jsonify(restaurant.to_dict())

@admin_bp.route('/api/analytics/summary', methods=['GET'])
@admin_required
def get_analytics_summary():
    """Get analytics summary for admin dashboard"""
    
    # Total counts
    total_restaurants = Restaurant.query.count()
    total_managers = User.query.filter_by(role='manager').count()
    total_categories = MenuCategory.query.count()
    total_menu_items = MenuItem.query.count()
    
    # Recent activity
    recent_restaurants = Restaurant.query.order_by(Restaurant.created_at.desc()).limit(5).all()
    
    # View statistics
    today = datetime.utcnow().date()
    week_ago = today - timedelta(days=7)
    
    recent_views = db.session.query(
        db.func.sum(MenuViewAnalytics.view_count)
    ).filter(MenuViewAnalytics.date >= week_ago).scalar() or 0
    
    return jsonify({
        'summary': {
            'restaurants': total_restaurants,
            'managers': total_managers,
            'categories': total_categories,
            'menu_items': total_menu_items,
            'recent_views': recent_views
        },
        'recent_restaurants': [r.to_dict() for r in recent_restaurants]
    })
    
@admin_bp.routee('/add_restaurant', methods=['GET', 'POST'])
@admin_required
def add_restaurant():
    if request.method == 'POST':
        name = request.form.get('name')
        description = request.form.get('description')
        logo_url = request.form.get('logo_url')

        new_restaurant = Restaurant(name=name, description=description, logo_url=logo_url)
        db.session.add(new_restaurant)
        db.session.commit()
        flash("Restaurant added successfully!", "success")
        return redirect(url_for('public.home'))

    return render_template('owner/add_restaurant.html')