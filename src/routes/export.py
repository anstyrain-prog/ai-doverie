from flask import Blueprint, request, jsonify, send_file
from src.db import db
from src.models.models import Appeal, ActionPlan, Municipality # Обновленный импорт
from src.services.export_service import ExportService
from src.routes.auth import require_auth, filter_by_user_municipalities
import os

export_bp = Blueprint("export", __name__)
export_service = ExportService()

@export_bp.route("/export/appeals", methods=["GET"])
@require_auth
def export_appeals():
    """Экспорт обращений в Excel"""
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
            
        appeals = query.all()
        
        if not appeals:
            return jsonify({"message": "Нет обращений для экспорта"}), 404
        
        file_path = export_service.export_appeals_to_excel(appeals)
        
        return send_file(file_path, as_attachment=True, download_name="appeals.xlsx")
        
    except Exception as e:
        return jsonify({"error": f"Ошибка при экспорте обращений: {str(e)}"}), 500

@export_bp.route("/export/plan/<int:plan_id>/<file_format>", methods=["GET"])
@require_auth
def export_action_plan(plan_id, file_format):
    """Экспорт плана действий в PDF или DOCX"""
    try:
        plan = ActionPlan.query.get_or_404(plan_id)
        
        # Проверяем доступ пользователя к плану
        if not request.current_user.can_access_municipality(plan.municipality_id):
            return jsonify({"error": "Нет доступа к данному плану"}), 403
            
        if file_format not in ["pdf", "docx"]:
            return jsonify({"error": "Неподдерживаемый формат файла. Доступны: pdf, docx"}), 400
            
        file_path = export_service.export_action_plan(plan, file_format)
        
        return send_file(file_path, as_attachment=True, download_name=f"action_plan_{plan.id}.{file_format}")
        
    except Exception as e:
        return jsonify({"error": f"Ошибка при экспорте плана действий: {str(e)}"}), 500


