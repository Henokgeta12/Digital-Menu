from flask import Blueprint, request, jsonify, session, redirect, url_for, render_template
from app import db
from app.models import User

auth_bp = Blueprint('auth', __name__)

@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'GET':
        return render_template('auth/login.html')
    
    data = request.get_json() if request.is_json else request.form
    
    email = data.get('email')
    password = data.get('password')
    
    if not email or not password:
        return jsonify({"error": "Email and password are required"}), 400
    
    user = User.query.filter_by(email=email, is_active=True).first()
    
    if user and user.check_password(password):
        session['user_id'] = user.id
        session['user_role'] = user.role
        
        if request.is_json:
            return jsonify({
                "message": "Login successful",
                "user": user.to_dict(),
                "redirect": url_for('owner.owner_dashboard' if user.role == 'manager' else 'admin.admin_dashboard')
            })
        else:
            return redirect(url_for('owner.owner_dashboard' if user.role == 'manager' else 'admin.admin_dashboard'))
    
    return jsonify({"error": "Invalid credentials"}), 401

@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'GET':
        return render_template('auth/register.html')
    
    data = request.get_json() if request.is_json else request.form
    
    if not data or not data.get('email') or not data.get('password') or not data.get('name'):
        return jsonify({"error": "Missing required fields"}), 400
    
    if User.query.filter_by(email=data['email']).first():
        return jsonify({"error": "User already exists"}), 409
    
    user = User(
        email=data['email'],
        name=data['name'],
        role='manager'  # Default role for new registrations
    )
    user.set_password(data['password'])
    
    db.session.add(user)
    db.session.commit()
    
    if request.is_json:
        return jsonify({
            "message": "Registration successful",
            "redirect": url_for('auth.login')
        }), 201
    else:
        return redirect(url_for('auth.login'))

@auth_bp.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('public.index'))