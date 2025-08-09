import pandas as pd
from docx import Document
from docx.shared import Inches
from fpdf import FPDF
import os

class ExportService:
    def export_appeals_to_excel(self, appeals):
        data = []
        for appeal in appeals:
            data.append({
                "ID": appeal.id,
                "Источник": appeal.source,
                "Дата": appeal.date.strftime("%Y-%m-%d %H:%M:%S"),
                "Адрес": appeal.address,
                "Текст обращения": appeal.text_content,
                "Категория": appeal.category,
                "Широта": appeal.latitude,
                "Долгота": appeal.longitude,
                "Муниципалитет": appeal.municipality.name if appeal.municipality else ""
            })
        
        df = pd.DataFrame(data)
        file_path = "appeals_export.xlsx"
        df.to_excel(file_path, index=False)
        return file_path

    def export_action_plan(self, action_plan, file_format):
        if file_format == "pdf":
            return self._export_plan_to_pdf(action_plan)
        elif file_format == "docx":
            return self._export_plan_to_docx(action_plan)
        else:
            raise ValueError("Неподдерживаемый формат файла")

    def _export_plan_to_pdf(self, action_plan):
        pdf = FPDF()
        pdf.add_page()
        pdf.set_font("Arial", size=12)
        pdf.multi_cell(0, 10, f"План действий по категории: {action_plan.category}")
        pdf.multi_cell(0, 10, f"Ответственный: {action_plan.responsible_deputy}")
        pdf.multi_cell(0, 10, f"Муниципалитет: {action_plan.municipality.name}")
        pdf.multi_cell(0, 10, f"Дата создания: {action_plan.created_at.strftime('%Y-%m-%d %H:%M:%S')}") # Исправлено здесь
        pdf.ln(10)
        pdf.multi_cell(0, 10, action_plan.plan_content)
        
        file_path = f"action_plan_{action_plan.id}.pdf"
        pdf.output(file_path)
        return file_path

    def _export_plan_to_docx(self, action_plan):
        document = Document()
        document.add_heading(f"План действий по категории: {action_plan.category}", level=1)
        document.add_paragraph(f"Ответственный: {action_plan.responsible_deputy}")
        document.add_paragraph(f"Муниципалитет: {action_plan.municipality.name}")
        document.add_paragraph(f"Дата создания: {action_plan.created_at.strftime('%Y-%m-%d %H:%M:%S')}") # Исправлено здесь
        document.add_paragraph("\n")
        document.add_paragraph(action_plan.plan_content)
        
        file_path = f"action_plan_{action_plan.id}.docx"
        document.save(file_path)
        return file_path


