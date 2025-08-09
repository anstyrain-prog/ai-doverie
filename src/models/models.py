from src.db import db
from sqlalchemy.orm import relationship
from werkzeug.security import generate_password_hash, check_password_hash
import enum
from datetime import datetime

class UserRole(enum.Enum):
    ADMIN = "admin"
    MUNICIPALITY_USER = "municipality_user"

class Municipality(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(80), unique=True, nullable=False)
    code = db.Column(db.String(80), unique=True, nullable=False)
    description = db.Column(db.String(200))
    users = relationship("User", back_populates="municipality")
    appeals = relationship("Appeal", back_populates="municipality")
    action_plans = relationship("ActionPlan", back_populates="municipality")

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "code": self.code,
            "description": self.description
        }

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(128))
    full_name = db.Column(db.String(120))
    position = db.Column(db.String(120))
    role = db.Column(db.Enum(UserRole), nullable=False)
    municipality_id = db.Column(db.Integer, db.ForeignKey("municipality.id"), nullable=True)
    municipality = relationship("Municipality", back_populates="users")

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def is_admin(self):
        return self.role == UserRole.ADMIN

    def can_access_municipality(self, municipality_id):
        if self.is_admin():
            return True
        return self.municipality_id == municipality_id

    def get_accessible_municipalities(self):
        if self.is_admin():
            return Municipality.query.all()
        elif self.municipality_id:
            return [self.municipality]
        return []

    def to_dict(self):
        return {
            "id": self.id,
            "username": self.username,
            "email": self.email,
            "full_name": self.full_name,
            "position": self.position,
            "role": self.role.value,
            "municipality_id": self.municipality_id,
            "municipality_name": self.municipality.name if self.municipality else None
        }

class Appeal(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    source = db.Column(db.String(120), nullable=False)
    date = db.Column(db.DateTime, default=datetime.utcnow)
    address = db.Column(db.String(200))
    text_content = db.Column(db.Text, nullable=False)
    category = db.Column(db.String(120))
    latitude = db.Column(db.Float)
    longitude = db.Column(db.Float)
    original_filename = db.Column(db.String(200))
    municipality_id = db.Column(db.Integer, db.ForeignKey("municipality.id"), nullable=False)
    municipality = relationship("Municipality", back_populates="appeals")

    def to_dict(self):
        return {
            "id": self.id,
            "source": self.source,
            "date": self.date.isoformat(),
            "address": self.address,
            "text_content": self.text_content,
            "category": self.category,
            "latitude": self.latitude,
            "longitude": self.longitude,
            "original_filename": self.original_filename,
            "municipality_id": self.municipality_id,
            "municipality_name": self.municipality.name if self.municipality else None
        }

class Category(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(80), unique=True, nullable=False)
    description = db.Column(db.String(200))

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description
        }

class ActionPlan(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    category = db.Column(db.String(120), nullable=False)
    responsible_deputy = db.Column(db.String(120))
    plan_content = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    municipality_id = db.Column(db.Integer, db.ForeignKey("municipality.id"), nullable=False)
    municipality = relationship("Municipality", back_populates="action_plans")

    def to_dict(self):
        return {
            "id": self.id,
            "category": self.category,
            "responsible_deputy": self.responsible_deputy,
            "plan_content": self.plan_content,
            "created_at": self.created_at.isoformat(),
            "municipality_id": self.municipality_id,
            "municipality_name": self.municipality.name if self.municipality else None
        }


