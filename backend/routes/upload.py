from flask import Blueprint, jsonify

upload_bp = Blueprint("upload", __name__)

@upload_bp.route("/upload", methods=["POST"])
def upload_file():
    # Scaffolded for future upload pipeline
    return jsonify({"message": "Upload endpoint scaffolded. Use /analyse route for analysis upload."})
