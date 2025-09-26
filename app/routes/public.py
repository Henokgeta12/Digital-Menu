from flask import Blueprint, jsonify, request, send_file
from app import db
from app.models import Restaurant, MenuViewAnalytics
from app.utils.qr_generator import generate_qr_code
from flask import url_for, render_template
from datetime import datetime

public_bp = Blueprint('public', __name__)

def generate_slug(name):
    """Generate a URL-friendly slug from a name"""
    slug = name.lower().replace(' ', '-')
    slug = ''.join(c for c in slug if c.isalnum() or c == '-')
    
    base_slug = slug
    counter = 1
    while Restaurant.query.filter_by(slug=slug).first() is not None:
        slug = f"{base_slug}-{counter}"
        counter += 1
    return slug

@public_bp.route('/')
def index():
    return render_template('index.html')

@public_bp.route('/restaurants', methods=['GET'])
def get_restaurants():
    """Get all active restaurants"""
    restaurants = Restaurant.query.filter_by(is_active=True).all()
    return jsonify([restaurant.to_dict() for restaurant in restaurants])

@public_bp.route('/restaurants/<slug>', methods=['GET'])
def get_restaurant(slug):
    """Get a specific restaurant by slug"""
    restaurant = Restaurant.query.filter_by(slug=slug, is_active=True).first()
    if not restaurant:
        return jsonify({"error": "Restaurant not found"}), 404
    
    # Track view for analytics
    today = datetime.utcnow().date()
    analytics = MenuViewAnalytics.query.filter_by(
        restaurant_id=restaurant.id, date=today
    ).first()
    
    if analytics:
        analytics.view_count += 1
    else:
        analytics = MenuViewAnalytics(
            restaurant_id=restaurant.id,
            date=today,
            view_count=1,
            unique_visitors=1
        )
        db.session.add(analytics)
    
    db.session.commit()
    
    return jsonify(restaurant.to_dict())

@public_bp.route('/restaurants/<slug>/qr', methods=['GET'])
def get_restaurant_qr(slug):
    """Get QR code for a restaurant"""
    restaurant = Restaurant.query.filter_by(slug=slug, is_active=True).first()
    if not restaurant:
        return jsonify({"error": "Restaurant not found"}), 404
    
    # Generate QR code for the restaurant's menu URL
    menu_url = f"{request.host_url}restaurants/{restaurant.slug}"
    qr_buffer = generate_qr_code(menu_url)
    
    return send_file(qr_buffer, mimetype='image/png')