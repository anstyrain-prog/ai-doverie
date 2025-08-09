import os
import uuid
from flask import Blueprint, request, jsonify, current_app
from werkzeug.utils import secure_filename
from src.db import db
from src.models.models import Appeal, Category, ActionPlan, Municipality # Обновленный импорт
from src.services.file_processor import FileProcessor
from src.services.ai_service import AIService
from src.services.geocoding_service import GeocodingService
from src.routes.auth import require_auth, require_admin, filter_by_user_municipalities
from datetime import datetime, timedelta
import json

appeals_bp = Blueprint("appeals", __name__)

# Инициализация сервисов
file_processor = FileProcessor()
geocoding_service = GeocodingService()

# Получаем API ключ из переменных окружения
OPENAI_API_KEY = os.environ.get("OPENAI_API_KEY", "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")
ai_service = AIService(OPENAI_API_KEY)

UPLOAD_FOLDER = "uploads"
ALLOWED_EXTENSIONS = {"xlsx", "xls", "pdf", "docx", "doc"}

def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS

@appeals_bp.route("/upload", methods=["POST"])
@require_auth
def upload_file():
    """Загрузка и обработка файла с обращениями"""
    try:
        if "file" not in request.files:
            return jsonify({"error": "Файл не найден"}), 400
        
        file = request.files["file"]
        if file.filename == "":
            return jsonify({"error": "Файл не выбран"}), 400
        
        # Получаем municipality_id из запроса или из текущего пользователя
        municipality_id = request.form.get("municipality_id", type=int)
        current_user = request.current_user
        
        if not municipality_id:
            if current_user.is_admin():
                return jsonify({"error": "Для администратора необходимо указать municipality_id"}), 400
            else:
                municipality_id = current_user.municipality_id
        
        # Проверяем доступ пользователя к указанному муниципалитету
        if not current_user.can_access_municipality(municipality_id):
            return jsonify({"error": "Нет доступа к указанному муниципалитету"}), 403
        
        if file and allowed_file(file.filename):
            # Создаем папку для загрузок если её нет
            upload_path = os.path.join(current_app.root_path, UPLOAD_FOLDER)
            os.makedirs(upload_path, exist_ok=True)
            
            # Генерируем уникальное имя файла
            filename = secure_filename(file.filename)
            unique_filename = f"{uuid.uuid4()}_{filename}"
            file_path = os.path.join(upload_path, unique_filename)
            
            # Сохраняем файл
            file.save(file_path)
            
            # Обрабатываем файл
            appeals_data = file_processor.process_file(file_path, filename)
            
            # Сохраняем обращения в базу данных
            saved_appeals = []
            for appeal_data in appeals_data:
                # Анализируем обращение с помощью ИИ
                ai_analysis = ai_service.analyze_and_categorize_appeal(
                    appeal_data["text_content"],
                    appeal_data.get("address", ""),
                )
                
                # Получаем координаты для адреса
                latitude, longitude = None, None
                if appeal_data.get("address"):
                    latitude, longitude = geocoding_service.get_coordinates(appeal_data["address"])
                
                # Создаем новое обращение
                appeal = Appeal(
                    source=appeal_data["source"],
                    date=appeal_data["date"],
                    address=appeal_data.get("address"),
                    text_content=appeal_data["text_content"],
                    category=ai_analysis.get("category", appeal_data.get("category")),
                    latitude=latitude,
                    longitude=longitude,
                    original_filename=appeal_data["original_filename"],
                    municipality_id=municipality_id  # Привязываем к муниципалитету
                )
                
                db.session.add(appeal)
                db.session.flush()  # Получаем ID
                
                saved_appeals.append({
                    "id": appeal.id,
                    "category": appeal.category,
                    "text_preview": appeal.text_content[:100] + "..." if len(appeal.text_content) > 100 else appeal.text_content,
                    "ai_analysis": ai_analysis,
                })
            
            db.session.commit()
            
            # Удаляем временный файл
            os.remove(file_path)
            
            return jsonify({
                "message": f"Успешно обработано {len(saved_appeals)} обращений",
                "appeals": saved_appeals,
            }), 200
        
        return jsonify({"error": "Неподдерживаемый формат файла"}), 400
        
    except Exception as e:
        db.session.rollback()
        return jsonify({"error": f"Ошибка при обработке файла: {str(e)}"}), 500

@appeals_bp.route("/appeals", methods=["GET"])
@require_auth
def get_appeals():
    """Получение списка всех обращений"""
    try:
        page = request.args.get("page", 1, type=int)
        per_page = request.args.get("per_page", 20, type=int)
        category = request.args.get("category")
        municipality_id = request.args.get("municipality_id", type=int)
        
        query = Appeal.query
        
        # Фильтруем по муниципалитету, если указан и пользователь имеет доступ
        if municipality_id:
            if not request.current_user.can_access_municipality(municipality_id):
                return jsonify({"error": "Нет доступа к указанному муниципалитету"}), 403
            query = query.filter(Appeal.municipality_id == municipality_id)
        else:
            # Если муниципалитет не указан, фильтруем по доступным пользователю
            query = filter_by_user_municipalities(query, Appeal)
        
        if category:
            query = query.filter(Appeal.category == category)
        
        appeals = query.paginate(
            page=page,
            per_page=per_page,
            error_out=False
        )
        
        return jsonify({
            "appeals": [appeal.to_dict() for appeal in appeals.items],
            "total": appeals.total,
            "pages": appeals.pages,
            "current_page": page,
        }), 200
        
    except Exception as e:
        return jsonify({"error": f"Ошибка при получении обращений: {str(e)}"}), 500

@appeals_bp.route("/appeals/<int:appeal_id>", methods=["GET"])
@require_auth
def get_appeal(appeal_id):
    """Получение конкретного обращения"""
    try:
        appeal = Appeal.query.get_or_404(appeal_id)
        
        # Проверяем доступ пользователя к обращению
        if not request.current_user.can_access_municipality(appeal.municipality_id):
            return jsonify({"error": "Нет доступа к данному обращению"}), 403
            
        return jsonify(appeal.to_dict()), 200
        
    except Exception as e:
        return jsonify({"error": f"Ошибка при получении обращения: {str(e)}"}), 500

@appeals_bp.route("/categories", methods=["GET"])
@require_auth
def get_categories():
    """Получение списка категорий"""
    try:
        categories = Category.query.all()
        
        return jsonify([category.to_dict() for category in categories]), 200
        
    except Exception as e:
        return jsonify({"error": f"Ошибка при получении категорий: {str(e)}"}), 500

@appeals_bp.route("/analytics", methods=["GET"])
@require_auth
def get_analytics():
    """Получение аналитики по обращениям"""
    try:
        municipality_id = request.args.get("municipality_id", type=int)
        
        query = Appeal.query
        
        # Фильтруем по муниципалитету, если указан и пользователь имеет доступ
        if municipality_id:
            if not request.current_user.can_access_municipality(municipality_id):
                return jsonify({"error": "Нет доступа к указанному муниципалитету"}), 403
            query = query.filter(Appeal.municipality_id == municipality_id)
        else:
            # Если муниципалитет не указан, фильтруем по доступным пользователю
            query = filter_by_user_municipalities(query, Appeal)

        # Общая статистика
        total_appeals = query.count()
        
        # Статистика по категориям
        category_stats = db.session.query(
            Appeal.category,
            db.func.count(Appeal.id).label("count")
        ).filter(Appeal.id.in_(query.with_entities(Appeal.id))).group_by(Appeal.category).all()
        
        # Статистика по датам (последние 30 дней)
        thirty_days_ago = datetime.now() - timedelta(days=30)
        
        recent_appeals = db.session.query(
            db.func.date(Appeal.date).label("date"),
            db.func.count(Appeal.id).label("count")
        ).filter(Appeal.id.in_(query.with_entities(Appeal.id)))
        
        recent_appeals = recent_appeals.filter(Appeal.date >= thirty_days_ago).group_by(
            db.func.date(Appeal.date)
        ).all()
        
        return jsonify({
            "total_appeals": total_appeals,
            "category_stats": [{"category": cat, "count": count} for cat, count in category_stats],
            "recent_appeals": [{"date": str(date), "count": count} for date, count in recent_appeals],
        }), 200
        
    except Exception as e:
        return jsonify({"error": f"Ошибка при получении аналитики: {str(e)}"}), 500

@appeals_bp.route("/generate-plan/<category>", methods=["POST"])
@require_auth
def generate_action_plan(category):
    """Генерация плана действий для категории"""
    try:
        data = request.get_json()
        deputy_name = data.get("deputy_name", "")
        municipality_id = data.get("municipality_id", type=int)
        
        current_user = request.current_user
        
        if not municipality_id:
            if current_user.is_admin():
                return jsonify({"error": "Для администратора необходимо указать municipality_id"}), 400
            else:
                municipality_id = current_user.municipality_id
        
        # Проверяем доступ пользователя к указанному муниципалитету
        if not current_user.can_access_municipality(municipality_id):
            return jsonify({"error": "Нет доступа к указанному муниципалитету"}), 403
        
        # Получаем обращения по категории и муниципалитету
        appeals = Appeal.query.filter(
            Appeal.category == category,
            Appeal.municipality_id == municipality_id
        ).all()
        
        if not appeals:
            return jsonify({"error": f"Нет обращений по категории {category} для муниципалитета {municipality_id}"}), 404
        
        # Преобразуем в формат для ИИ
        appeals_data = [appeal.to_dict() for appeal in appeals]
        
        # Генерируем план действий
        plan_content = ai_service.generate_action_plan(appeals_data, category, deputy_name)
        
        # Анализируем риски
        risk_analysis = ai_service.analyze_risks_and_sentiment(appeals_data)
        
        # Генерируем контент для соцсетей
        social_content = ai_service.generate_social_media_content(category, plan_content)
        
        # Сохраняем план в базу данных
        action_plan = ActionPlan(
            category=category,
            responsible_deputy=deputy_name,
            plan_content=plan_content,
            municipality_id=municipality_id  # Привязываем к муниципалитету
        )
        
        db.session.add(action_plan)
        db.session.commit()
        
        return jsonify({
            "plan_id": action_plan.id,
            "plan_content": plan_content,
            "risk_analysis": risk_analysis,
            "social_content": social_content,
            "appeals_count": len(appeals),
        }), 200
        
    except Exception as e:
        return jsonify({"error": f"Ошибка при генерации плана: {str(e)}"}), 500

@appeals_bp.route("/plans", methods=["GET"])
@require_auth
def get_action_plans():
    """Получение списка планов действий"""
    try:
        municipality_id = request.args.get("municipality_id", type=int)
        
        query = ActionPlan.query.order_by(ActionPlan.created_at.desc())
        
        # Фильтруем по муниципалитету, если указан и пользователь имеет доступ
        if municipality_id:
            if not request.current_user.can_access_municipality(municipality_id):
                return jsonify({"error": "Нет доступа к указанному муниципалитету"}), 403
            query = query.filter(ActionPlan.municipality_id == municipality_id)
        else:
            # Если муниципалитет не указан, фильтруем по доступным пользователю
            query = filter_by_user_municipalities(query, ActionPlan)
            
        plans = query.all()
        return jsonify([plan.to_dict() for plan in plans]), 200
        
    except Exception as e:
        return jsonify({"error": f"Ошибка при получении планов: {str(e)}"}), 500

@appeals_bp.route("/plans/<int:plan_id>", methods=["GET"])
@require_auth
def get_action_plan(plan_id):
    """Получение конкретного плана действий"""
    try:
        plan = ActionPlan.query.get_or_404(plan_id)
        
        # Проверяем доступ пользователя к плану
        if not request.current_user.can_access_municipality(plan.municipality_id):
            return jsonify({"error": "Нет доступа к данному плану"}), 403
            
        return jsonify(plan.to_dict()), 200
        
    except Exception as e:
        return jsonify({"error": f"Ошибка при получении плана: {str(e)}"}), 500

@appeals_bp.route("/municipalities", methods=["GET"])
@require_auth
def get_municipalities():
    """Получение списка муниципалитетов, доступных текущему пользователю"""
    try:
        municipalities = request.current_user.get_accessible_municipalities()
        return jsonify([m.to_dict() for m in municipalities]), 200
    except Exception as e:
        return jsonify({"error": f"Ошибка при получении муниципалитетов: {str(e)}"}), 500


