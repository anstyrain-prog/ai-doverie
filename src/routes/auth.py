from flask import Blueprint, request, jsonify, current_app
from src.db import db
from src.models.models import User, UserRole, Municipality # Обновленный импорт
from functools import wraps
import jwt
import datetime
import os

auth_bp = Blueprint("auth", __name__)

SECRET_KEY = os.environ.get("SECRET_KEY", "asdf#FGSgvasgf$5$WGT")

def generate_token(user_id, role, municipality_id=None):
    payload = {
        "user_id": user_id,
        "role": role.value,
        "municipality_id": municipality_id,
        "exp": datetime.datetime.utcnow() + datetime.timedelta(hours=24)  # Token expires in 24 hours
    }
    return jwt.encode(payload, SECRET_KEY, algorithm="HS256")

def decode_token(token):
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=["HS256"])
        return payload
    except jwt.ExpiredSignatureError:
        return None  # Signature has expired
    except jwt.InvalidTokenError:
        return None  # Invalid token

def require_auth(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        token = request.headers.get("Authorization")
        if not token:
            return jsonify({"message": "Token is missing!"}), 401
        
        try:
            payload = decode_token(token.split(" ")[1])
            if not payload:
                return jsonify({"message": "Token is invalid or expired!"}), 401
            
            user = User.query.get(payload["user_id"])
            if not user:
                return jsonify({"message": "User not found!"}), 401
            
            request.current_user = user  # Добавляем текущего пользователя в объект запроса
            
        except Exception as e:
            return jsonify({"message": "Token is invalid!", "error": str(e)}), 401
        
        return f(*args, **kwargs)
    return decorated

def require_admin(f):
    @wraps(f)
    @require_auth
    def decorated(*args, **kwargs):
        if not request.current_user.is_admin():
            return jsonify({"message": "Admin access required!"}), 403
        return f(*args, **kwargs)
    return decorated

def filter_by_user_municipalities(query, model):
    user = request.current_user
    if user.is_admin():
        return query
    elif user.municipality_id:
        return query.filter(model.municipality_id == user.municipality_id)
    return query.filter(False) # Если пользователь не админ и не привязан к муниципалитету, не показывать ничего

@auth_bp.route("/register", methods=["POST"])
@require_admin
def register_user():
    data = request.get_json()
    username = data.get("username")
    email = data.get("email")
    password = data.get("password")
    full_name = data.get("full_name")
    position = data.get("position")
    role_str = data.get("role")
    municipality_id = data.get("municipality_id")

    if not all([username, email, password, role_str]):
        return jsonify({"message": "Missing required fields"}), 400

    try:
        role = UserRole[role_str.upper()]
    except KeyError:
        return jsonify({"message": "Invalid role"}), 400

    if User.query.filter_by(username=username).first():
        return jsonify({"message": "User already exists"}), 400

    if role == UserRole.MUNICIPALITY_USER and not municipality_id:
        return jsonify({"message": "Municipality ID is required for municipality users"}), 400

    if municipality_id:
        municipality = Municipality.query.get(municipality_id)
        if not municipality:
            return jsonify({"message": "Invalid municipality ID"}), 400

    new_user = User(
        username=username,
        email=email,
        full_name=full_name,
        position=position,
        role=role,
        municipality_id=municipality_id
    )
    new_user.set_password(password)

    db.session.add(new_user)
    db.session.commit()

    return jsonify({"message": "User registered successfully"}), 201

@auth_bp.route("/login", methods=["POST"])
def login_user():
    data = request.get_json()
    username = data.get("username")
    password = data.get("password")

    user = User.query.filter_by(username=username).first()

    if not user or not user.check_password(password):
        return jsonify({"message": "Invalid credentials"}), 401

    token = generate_token(user.id, user.role, user.municipality_id)
    return jsonify({"token": token}), 200

@auth_bp.route("/me", methods=["GET"])
@require_auth
def get_current_user():
    user = request.current_user
    return jsonify(user.to_dict()), 200

@auth_bp.route("/users", methods=["GET"])
@require_admin
def get_users():
    users = User.query.all()
    return jsonify([user.to_dict() for user in users]), 200


