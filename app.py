import os
from flask import Flask, redirect, url_for
from flask_login import LoginManager
from models.database import db, User
from config import Config


def create_app(config_class=Config):
    """Application factory for the MatsyaRoute Flask app."""
    app = Flask(__name__)
    app.config.from_object(config_class)

    # Initialize extensions
    db.init_app(app)

    login_manager = LoginManager()
    login_manager.login_view = 'auth.login'
    login_manager.login_message_category = 'info'
    login_manager.init_app(app)

    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(int(user_id))

    # Register blueprints
    from routes.auth import auth_bp
    from routes.dashboard import dashboard_bp
    from routes.boats import boats_bp
    from routes.bidding import bidding_bp
    from routes.logistics import logistics_bp
    from routes.api import api_bp

    app.register_blueprint(auth_bp, url_prefix='/auth')
    app.register_blueprint(dashboard_bp, url_prefix='/dashboard')
    app.register_blueprint(boats_bp, url_prefix='/boats')
    app.register_blueprint(bidding_bp, url_prefix='/bidding')
    app.register_blueprint(logistics_bp, url_prefix='/logistics')
    app.register_blueprint(api_bp, url_prefix='/api')

    @app.route('/')
    def index():
        return redirect(url_for('auth.login'))

    # Create tables
    with app.app_context():
        db.create_all()

    return app


if __name__ == '__main__':
    app = create_app()
    app.run(debug=True, port=5000)
