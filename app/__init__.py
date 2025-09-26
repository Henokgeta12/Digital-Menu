from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_cors import CORS
from .utils.extensions import db, jwt, migrate,login_manager
from config import Config
from dotenv import load_dotenv
from .models import User

load_dotenv()


def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)
    # Config.init_app(app)
    
    # Initialize extensions
    db.init_app(app)
    jwt.init_app(app)
    login_manager.init_app(app)
    migrate.init_app(app, db)
    CORS(app)
    
    # Register blueprints
    from app.routes.public import public_bp
    from app.routes.owner import owner_bp
    from app.routes.error_handler import errors_bp
    
    app.register_blueprint(errors_bp)
    app.register_blueprint(public_bp)
    app.register_blueprint(owner_bp, url_prefix='/owner')
    
    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(int(user_id))
    
    return app