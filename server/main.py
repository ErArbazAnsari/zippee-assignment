from flask import Flask
from flask_jwt_extended import JWTManager
from flask_cors import CORS
from flasgger import Swagger
from config import Config
from db import init_db, init_app
from routes import routes
from controllers import auth


def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)

    # Enable CORS
    CORS(app, resources={r"/*": {"origins": "*", "methods": [
         "GET", "POST", "PUT", "DELETE", "OPTIONS"], "allow_headers": ["Content-Type", "Authorization"]}})

    # Initialize database
    init_app(app)

    # Initialize JWT
    JWTManager(app)

    # Configure Swagger with security scheme
    swagger_config = {
        "headers": [],
        "specs": [
            {
                "endpoint": 'apispec',
                "route": '/apispec.json',
                "rule_filter": lambda rule: True,
                "model_filter": lambda tag: True,
            }
        ],
        "static_url_path": "/flasgger_static",
        "swagger_ui": True,
        "specs_route": "/apidocs/"
    }

    swagger_template = {
        "swagger": "2.0",
        "info": {
            "title": "Task Manager API",
            "description": "A RESTful API for task management with user authentication",
            "contact": {
                "email": "support@taskmanager.com"
            },
            "version": "1.0.0"
        },
        "host": "127.0.0.1:5000",
        "basePath": "/",
        "schemes": ["http"],
        "securityDefinitions": {
            "Bearer": {
                "type": "apiKey",
                "name": "Authorization",
                "in": "header",
                "description": 'JWT Authorization header using the Bearer scheme (Example: "Authorization: Bearer {token}")'
            }
        },
        "security": [
            {"Bearer": []}
        ]
    }

    # Initialize Swagger for API documentation
    swagger = Swagger(app, config=swagger_config, template=swagger_template)

    # Register blueprints
    app.register_blueprint(routes.bp)
    app.register_blueprint(auth.bp)

    # Initialize database tables on first run
    with app.app_context():
        init_db()

    return app


app = create_app()

if __name__ == '__main__':
    app.run(host="127.0.0.1", port=5000, debug=True)
