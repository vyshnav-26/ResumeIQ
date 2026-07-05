from flask import Blueprint, jsonify

auth_bp = Blueprint("auth", __name__)

@auth_bp.route("/login", methods=["POST"])
def login():
    return jsonify({"message": "Auth login endpoint scaffolded."})

@auth_bp.route("/logout", methods=["POST"])
def logout():
    return jsonify({"message": "Auth logout endpoint scaffolded."})
