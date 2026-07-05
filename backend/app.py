import os
from flask import Flask, render_template, jsonify

def create_app():
    # Define absolute paths for templates and static folders relative to this package file
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    template_dir = os.path.join(base_dir, "templates")
    static_dir = os.path.join(base_dir, "static")

    app = Flask(
        __name__, 
        template_folder=template_dir, 
        static_folder=static_dir
    )
    
    # Configure limits
    app.config['MAX_CONTENT_LENGTH'] = 15 * 1024 * 1024  # 15 MB limit
    app.config['SECRET_KEY'] = os.getenv("SECRET_KEY", "resume_iq_v2_secret_key_dev")

    # Import blueprints
    from backend.routes.analyse import analyse_bp
    from backend.routes.upload import upload_bp
    from backend.routes.auth import auth_bp

    # Register blueprints
    app.register_blueprint(analyse_bp)
    app.register_blueprint(upload_bp)
    app.register_blueprint(auth_bp)

    # Home route
    @app.route("/")
    def index():
        return render_template("index.html")

    # Global Error Handler
    @app.errorhandler(413)
    def request_entity_too_large(error):
        return jsonify({"error": "File size exceeds the 15MB limit."}), 413

    @app.errorhandler(404)
    def not_found(error):
        return jsonify({"error": "Endpoint not found."}), 404

    @app.errorhandler(500)
    def internal_error(error):
        return jsonify({"error": "An internal server error occurred. Please try again later."}), 500

    return app
