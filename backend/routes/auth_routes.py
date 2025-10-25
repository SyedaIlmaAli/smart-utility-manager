from flask import Blueprint, request, jsonify
from models import db, User
from werkzeug.security import generate_password_hash, check_password_hash
from flask_jwt_extended import create_access_token

auth_bp = Blueprint("auth", __name__, url_prefix="/auth")

@auth_bp.route("/register", methods=["POST"])
def register():
    data = request.get_json()
    name = data.get("name")
    email = data.get("email")
    phone = data.get("phone")
    password = data.get("password")

    if not password or not (email or phone):
        return jsonify({"error": "Email or phone, and password required"}), 400

    if email and User.query.filter_by(email=email).first():
        return jsonify({"error": "Email already registered"}), 400
    if phone and User.query.filter_by(phone=phone).first():
        return jsonify({"error": "Phone already registered"}), 400

    hashed = generate_password_hash(password)
    user = User(name=name, email=email, phone=phone, password_hash=hashed)
    db.session.add(user)
    db.session.commit()

    return jsonify({"message": "User registered", "user_id": user.user_id}), 201

@auth_bp.route("/login", methods=["POST"])
def login():
    data = request.get_json()
    identifier = data.get("email") or data.get("phone")
    password = data.get("password")

    if not identifier or not password:
        return jsonify({"error": "Email/Phone and password required"}), 400

    user = User.query.filter((User.email == identifier) | (User.phone == identifier)).first()
    if not user or not check_password_hash(user.password_hash, password):
        return jsonify({"error": "Invalid credentials"}), 401

    token = create_access_token(identity=user.user_id)
    return jsonify({"access_token": token, "user_id": user.user_id, "message": "Login successful"})
