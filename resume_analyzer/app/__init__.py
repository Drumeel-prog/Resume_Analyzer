from flask import Flask, jsonify, request
from flask_sqlalchemy import SQLAlchemy # type: ignore
from flask_login import LoginManager
import os

db = SQLAlchemy()
login_manager = LoginManager()

def create_app(config_name='development'):
    """Application factory"""
    from config import config_by_name
    
    app = Flask(__name__)
    app.config.from_object(config_by_name[config_name])
    
    # Create upload directory if it doesn't exist
    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
    os.makedirs(app.config['DATABASE_FOLDER'], exist_ok=True)
    
    # Try to configure OCR (non-blocking - app works without it)
    try:
        from app.ocr_config import configure_ocr
        configure_ocr()
    except Exception:
        # OCR configuration failed - that's OK, app continues
        pass
    
    # Initialize database
    db.init_app(app)

    # Initialize Flask-Login
    login_manager.init_app(app)
    login_manager.login_view = 'auth.login'
    login_manager.login_message = 'Please log in to access this page.'
    login_manager.login_message_category = 'error'

    @login_manager.unauthorized_handler
    def unauthorized():
        """API routes (fetch/AJAX calls) get a JSON 401 instead of an HTML
        redirect, since the frontend JS can't follow a redirect and parse
        it as JSON. Regular page routes still redirect to the login page."""
        if request.path.startswith('/api/'):
            return jsonify({'success': False, 'error': 'Authentication required'}), 401
        from flask import redirect, url_for, flash
        flash(login_manager.login_message, login_manager.login_message_category)
        return redirect(url_for('auth.login', next=request.path))

    from app.models import User

    @login_manager.user_loader
    def load_user(user_id):
        """Reload the user object from the user ID stored in the session"""
        return User.query.get(int(user_id))
    
    # Register blueprints
    from app.routes import main_bp, api_bp
    from app.auth import auth_bp
    app.register_blueprint(main_bp)
    app.register_blueprint(api_bp, url_prefix='/api')
    app.register_blueprint(auth_bp, url_prefix='/auth')
    
    # Create database tables
    with app.app_context():
        db.create_all()
    
    return app
