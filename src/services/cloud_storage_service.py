from google.cloud import storage
import os
import uuid
from datetime import datetime
from werkzeug.utils import secure_filename

class CloudStorageService:
    def __init__(self, bucket_name=None):
        self.bucket_name = bucket_name or os.environ.get('GOOGLE_CLOUD_STORAGE_BUCKET')
        if not self.bucket_name:
            raise ValueError("Google Cloud Storage bucket name not provided")
        
        # Инициализация клиента Google Cloud Storage
        self.client = storage.Client()
        self.bucket = self.client.bucket(self.bucket_name)
    
    def upload_file(self, file, folder='uploads', municipality_id=None):
        """
        Загружает файл в Google Cloud Storage
        
        Args:
            file: Werkzeug FileStorage объект
            folder: Папка в бакете для сохранения файла
            municipality_id: ID муниципалитета для организации файлов
            
        Returns:
            dict: Информация о загруженном файле
        """
        try:
            # Генерируем уникальное имя файла
            original_filename = secure_filename(file.filename)
            file_extension = original_filename.rsplit('.', 1)[1].lower() if '.' in original_filename else ''
            unique_filename = f"{uuid.uuid4().hex}.{file_extension}"
            
            # Формируем путь в бакете
            if municipality_id:
                blob_name = f"{folder}/municipality_{municipality_id}/{unique_filename}"
            else:
                blob_name = f"{folder}/{unique_filename}"
            
            # Создаем blob (объект в Cloud Storage)
            blob = self.bucket.blob(blob_name)
            
            # Устанавливаем метаданные
            blob.metadata = {
                'original_filename': original_filename,
                'uploaded_at': datetime.utcnow().isoformat(),
                'municipality_id': str(municipality_id) if municipality_id else None
            }
            
            # Устанавливаем content type
            if file_extension == 'pdf':
                blob.content_type = 'application/pdf'
            elif file_extension in ['xlsx', 'xls']:
                blob.content_type = 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
            elif file_extension in ['docx', 'doc']:
                blob.content_type = 'application/vnd.openxmlformats-officedocument.wordprocessingml.document'
            else:
                blob.content_type = 'application/octet-stream'
            
            # Загружаем файл
            file.seek(0)  # Убеждаемся, что читаем с начала файла
            blob.upload_from_file(file)
            
            return {
                'success': True,
                'blob_name': blob_name,
                'original_filename': original_filename,
                'unique_filename': unique_filename,
                'public_url': blob.public_url,
                'size': blob.size
            }
            
        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }
    
    def download_file(self, blob_name):
        """
        Скачивает файл из Google Cloud Storage
        
        Args:
            blob_name: Имя blob в бакете
            
        Returns:
            bytes: Содержимое файла
        """
        try:
            blob = self.bucket.blob(blob_name)
            return blob.download_as_bytes()
        except Exception as e:
            raise Exception(f"Ошибка при скачивании файла: {str(e)}")
    
    def download_file_to_temp(self, blob_name):
        """
        Скачивает файл во временную папку для обработки
        
        Args:
            blob_name: Имя blob в бакете
            
        Returns:
            str: Путь к временному файлу
        """
        import tempfile
        
        try:
            blob = self.bucket.blob(blob_name)
            
            # Создаем временный файл
            temp_file = tempfile.NamedTemporaryFile(delete=False)
            blob.download_to_filename(temp_file.name)
            
            return temp_file.name
            
        except Exception as e:
            raise Exception(f"Ошибка при скачивании файла во временную папку: {str(e)}")
    
    def delete_file(self, blob_name):
        """
        Удаляет файл из Google Cloud Storage
        
        Args:
            blob_name: Имя blob в бакете
            
        Returns:
            bool: True если файл успешно удален
        """
        try:
            blob = self.bucket.blob(blob_name)
            blob.delete()
            return True
        except Exception as e:
            print(f"Ошибка при удалении файла {blob_name}: {str(e)}")
            return False
    
    def list_files(self, prefix=None, municipality_id=None):
        """
        Получает список файлов в бакете
        
        Args:
            prefix: Префикс для фильтрации файлов
            municipality_id: ID муниципалитета для фильтрации
            
        Returns:
            list: Список файлов
        """
        try:
            if municipality_id:
                prefix = f"uploads/municipality_{municipality_id}/"
            elif prefix is None:
                prefix = "uploads/"
            
            blobs = self.client.list_blobs(self.bucket_name, prefix=prefix)
            
            files = []
            for blob in blobs:
                files.append({
                    'name': blob.name,
                    'size': blob.size,
                    'created': blob.time_created,
                    'updated': blob.updated,
                    'metadata': blob.metadata or {}
                })
            
            return files
            
        except Exception as e:
            print(f"Ошибка при получении списка файлов: {str(e)}")
            return []
    
    def get_file_info(self, blob_name):
        """
        Получает информацию о файле
        
        Args:
            blob_name: Имя blob в бакете
            
        Returns:
            dict: Информация о файле
        """
        try:
            blob = self.bucket.blob(blob_name)
            blob.reload()  # Обновляем информацию о blob
            
            return {
                'name': blob.name,
                'size': blob.size,
                'created': blob.time_created,
                'updated': blob.updated,
                'content_type': blob.content_type,
                'metadata': blob.metadata or {},
                'public_url': blob.public_url
            }
            
        except Exception as e:
            return None

