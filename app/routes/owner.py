from flask import Blueprint, request, jsonify, render_template, session, redirect, url_for
from app import db
from app.models import User, Restaurant, MenuCategory, MenuItem, MenuViewAnalytics
from app.utils.auth import manager_required
from app.utils.qr_generator import generate_qr_code
from datetime import datetime, timedelta
import base64
from io import BytesIO

owner_bp = Blueprint('owner', __name__, url_prefix='/owner')

@owner_bp.route('/')
@manager_required
def owner_dashboard():
    """Owner dashboard page"""
    return render_template('dashboard.html')

@owner_bp.route('/api/restaurant', methods=['GET'])
@manager_required
def get_my_restaurant():
    """Get the authenticated manager's restaurant"""
    user_id = session['user_id']
    user = User.query.get(user_id)
    
    if not user or not user.restaurant:
        return jsonify({"error": "Restaurant not found"}), 404
    
    return jsonify(user.restaurant.to_dict())

@owner_bp.route('/api/restaurant', methods=['PUT'])
@manager_required
def update_restaurant():
    """Update the authenticated manager's restaurant"""
    user_id = session['user_id']
    user = User.query.get(user_id)
    
    if not user or not user.restaurant:
        return jsonify({"error": "Restaurant not found"}), 404
    
    data = request.get_json()
    restaurant = user.restaurant
    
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
    
    restaurant.updated_at = datetime.utcnow()
    db.session.commit()
    
    return jsonify(restaurant.to_dict())

@owner_bp.route('/api/restaurant/qr', methods=['GET'])
@manager_required
def get_restaurant_qr():
    """Get QR code for the manager's restaurant"""
    user_id = session['user_id']
    user = User.query.get(user_id)
    
    if not user or not user.restaurant:
        return jsonify({"error": "Restaurant not found"}), 404
    
    # Generate QR code
    menu_url = f"{request.host_url}menu/{user.restaurant.slug}"
    qr_buffer = generate_qr_code(menu_url)
    
    # Convert to base64 for easy display
    qr_base64 = base64.b64encode(qr_buffer.getvalue()).decode()
    
    return jsonify({
        'qr_code': f"data:image/png;base64,{qr_base64}",
        'menu_url': menu_url
    })

@owner_bp.route('/api/restaurant/qr/download', methods=['GET'])
@manager_required
def download_qr_code():
    """Download QR code as PNG"""
    user_id = session['user_id']
    user = User.query.get(user_id)
    
    if not user or not user.restaurant:
        return jsonify({"error": "Restaurant not found"}), 404
    
    # Generate QR code
    menu_url = f"{request.host_url}menu/{user.restaurant.slug}"
    qr_buffer = generate_qr_code(menu_url)
    
    from flask import send_file
    return send_file(
        qr_buffer,
        mimetype='image/png',
        as_attachment=True,
        download_name=f'{user.restaurant.slug}-qrcode.png'
    )

@owner_bp.route('/api/categories', methods=['POST'])
@manager_required
def create_category():
    """Create a new menu category"""
    user_id = session['user_id']
    user = User.query.get(user_id)
    
    if not user or not user.restaurant:
        return jsonify({"error": "Restaurant not found"}), 404
    
    data = request.get_json()
    
    if not data or not data.get('name'):
        return jsonify({"error": "Category name is required"}), 400
    
    category = MenuCategory(
        name=data['name'],
        description=data.get('description'),
        order=data.get('order', 0),
        restaurant_id=user.restaurant.id
    )
    
    db.session.add(category)
    db.session.commit()
    
    return jsonify(category.to_dict()), 201

@owner_bp.route('/api/categories/<category_id>', methods=['PUT'])
@manager_required
def update_category(category_id):
    """Update a menu category"""
    user_id = session['user_id']
    user = User.query.get(user_id)
    
    if not user or not user.restaurant:
        return jsonify({"error": "Restaurant not found"}), 404
    
    category = MenuCategory.query.filter_by(
        id=category_id, restaurant_id=user.restaurant.id
    ).first()
    
    if not category:
        return jsonify({"error": "Category not found"}), 404
    
    data = request.get_json()
    
    if 'name' in data:
        category.name = data['name']
    
    if 'description' in data:
        category.description = data['description']
    
    if 'order' in data:
        category.order = data['order']
    
    if 'is_active' in data:
        category.is_active = data['is_active']
    
    db.session.commit()
    
    return jsonify(category.to_dict())

@owner_bp.route('/api/items', methods=['POST'])
@manager_required
def create_item():
    """Create a new menu item"""
    user_id = session['user_id']
    user = User.query.get(user_id)
    
    if not user or not user.restaurant:
        return jsonify({"error": "Restaurant not found"}), 404
    
    data = request.get_json()
    
    if not data or not data.get('name') or not data.get('price') or not data.get('category_id'):
        return jsonify({"error": "Name, price, and category are required"}), 400
    
    # Verify category belongs to user's restaurant
    category = MenuCategory.query.filter_by(
        id=data['category_id'], restaurant_id=user.restaurant.id
    ).first()
    
    if not category:
        return jsonify({"error": "Category not found"}), 404
    
    item = MenuItem(
        name=data['name'],
        description=data.get('description'),
        price=float(data['price']),
        image_url=data.get('image_url'),
        is_available=data.get('is_available', True),
        is_popular=data.get('is_popular', False),
        order=data.get('order', 0),
        category_id=data['category_id']
    )
    
    db.session.add(item)
    db.session.commit()
    
    return jsonify(item.to_dict()), 201

@owner_bp.route('/api/items/<item_id>', methods=['PUT'])
@manager_required
def update_item(item_id):
    """Update a menu item"""
    user_id = session['user_id']
    user = User.query.get(user_id)
    
    if not user or not user.restaurant:
        return jsonify({"error": "Restaurant not found"}), 404
    
    item = MenuItem.query.filter_by(id=item_id).first()
    
    if not item or item.category.restaurant_id != user.restaurant.id:
        return jsonify({"error": "Item not found"}), 404
    
    data = request.get_json()
    
    if 'name' in data:
        item.name = data['name']
    
    if 'description' in data:
        item.description = data['description']
    
    if 'price' in data:
        item.price = float(data['price'])
    
    if 'image_url' in data:
        item.image_url = data['image_url']
    
    if 'is_available' in data:
        item.is_available = data['is_available']
    
    if 'is_popular' in data:
        item.is_popular = data['is_popular']
    
    if 'order' in data:
        item.order = data['order']
    
    if 'category_id' in data:
        # Verify new category belongs to user's restaurant
        category = MenuCategory.query.filter_by(
            id=data['category_id'], restaurant_id=user.restaurant.id
        ).first()
        
        if not category:
            return jsonify({"error": "Category not found"}), 404
        
        item.category_id = data['category_id']
    
    item.updated_at = datetime.utcnow()
    db.session.commit()
    
    return jsonify(item.to_dict())

@owner_bp.route('/api/analytics', methods=['GET'])
@manager_required
def get_analytics():
    """Get analytics for the manager's restaurant"""
    user_id = session['user_id']
    user = User.query.get(user_id)
    
    if not user or not user.restaurant:
        return jsonify({"error": "Restaurant not found"}), 404
    
    # Get date range from query params or default to last 30 days
    days = int(request.args.get('days', 30))
    start_date = datetime.utcnow().date() - timedelta(days=days)
    
    analytics = MenuViewAnalytics.query.filter(
        MenuViewAnalytics.restaurant_id == user.restaurant.id,
        MenuViewAnalytics.date >= start_date
    ).order_by(MenuViewAnalytics.date).all()
    
    # Calculate totals
    total_views = sum(analytic.view_count for analytic in analytics)
    total_visitors = sum(analytic.unique_visitors for analytic in analytics)
    
    # Popular items
    popular_items = MenuItem.query.filter_by(
        category__restaurant_id=user.restaurant.id,
        is_popular=True
    ).limit(5).all()
    
    return jsonify({
        'analytics': [analytic.to_dict() for analytic in analytics],
        'summary': {
            'total_views': total_views,
            'total_visitors': total_visitors,
            'popular_items_count': len(popular_items)
        },
        'popular_items': [item.to_dict() for item in popular_items]
    })