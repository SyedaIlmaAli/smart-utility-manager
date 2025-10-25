from flask import Flask
from config import Config
from models import db
from flask_jwt_extended import JWTManager

def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    db.init_app(app)
    jwt = JWTManager(app)

    # Simple health route
    @app.route("/")
    def home():
        return "Smart Utility Manager Backend Running ✅"

    # Register blueprints
    from routes.auth_routes import auth_bp
    from routes.group_routes import group_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(group_bp)

    return app

app = create_app()

if __name__ == "__main__":
    with app.app_context():
        db.create_all()
    app.run(debug=True)
