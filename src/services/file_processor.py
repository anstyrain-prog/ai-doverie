import pandas as pd
import docx
from PyPDF2 import PdfReader
import io
from datetime import datetime

class FileProcessor:
    def process_file(self, file_path, original_filename):
        file_extension = original_filename.rsplit(".", 1)[1].lower()
        
        if file_extension in ["xlsx", "xls"]:
            return self._process_excel(file_path, original_filename)
        elif file_extension == "pdf":
            return self._process_pdf(file_path, original_filename)
        elif file_extension in ["docx", "doc"]:
            return self._process_word(file_path, original_filename)
        else:
            raise ValueError("Неподдерживаемый формат файла")

    def _process_excel(self, file_path, original_filename):
        df = pd.read_excel(file_path)
        appeals = []
        for index, row in df.iterrows():
            appeals.append({
                "source": original_filename, # Или можно взять из колонки, если есть
                "date": row.get("Дата", datetime.utcnow()),
                "address": row.get("Адрес", ""),
                "text_content": row.get("Текст обращения / поста", ""),
                "category": row.get("Категория (предварительная)", ""),
                "latitude": row.get("Геометка (широта)", None),
                "longitude": row.get("Геометка (долгота)", None),
                "original_filename": original_filename
            })
        return appeals

    def _process_pdf(self, file_path, original_filename):
        text = ""
        with open(file_path, "rb") as file:
            reader = PdfReader(file)
            for page in reader.pages:
                text += page.extract_text() or ""
        
        # Здесь потребуется более сложная логика для извлечения структурированных данных из PDF
        # Пока просто возвращаем весь текст как одно обращение
        return [{
            "source": original_filename,
            "date": datetime.utcnow(),
            "address": "", # Требуется ИИ или Regex для извлечения
            "text_content": text,
            "category": "", # Требуется ИИ для категоризации
            "latitude": None,
            "longitude": None,
            "original_filename": original_filename
        }]

    def _process_word(self, file_path, original_filename):
        doc = docx.Document(file_path)
        full_text = []
        for para in doc.paragraphs:
            full_text.append(para.text)
        text = "\n".join(full_text)
        
        # Здесь потребуется более сложная логика для извлечения структурированных данных из Word
        # Пока просто возвращаем весь текст как одно обращение
        return [{
            "source": original_filename,
            "date": datetime.utcnow(),
            "address": "", # Требуется ИИ или Regex для извлечения
            "text_content": text,
            "category": "", # Требуется ИИ для категоризации
            "latitude": None,
            "longitude": None,
            "original_filename": original_filename
        }]


