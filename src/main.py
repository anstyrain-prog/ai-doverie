import os
import sys
# DON\'T CHANGE THIS !!!
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from flask import Flask, send_from_directory, jsonify
from flask_cors import CORS
from src.db import db # Импортируем db из нового файла

def create_app():
    """Создает и настраивает Flask приложение"""
    app = Flask(__name__, static_folder=os.path.join(os.path.dirname(__file__), 'static'))
    
    # Настройки приложения
    app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'asdf#FGSgvasgf$5$WGT')
    app.config['MAX_CONTENT_LENGTH'] = 50 * 1024 * 1024  # 50MB max file size
    
    # Настройки базы данных
    db_path = os.path.join(os.path.dirname(__file__), 'database', 'app.db')
    app.config['SQLALCHEMY_DATABASE_URI'] = f'sqlite:///{db_path}'
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    
    # Настройки CORS
    CORS(app, origins="*", allow_headers=["Content-Type", "Authorization"])
    
    # Инициализируем базу данных
    db.init_app(app)
    
    # Импортируем модели после инициализации db
    from src.models.models import User, UserRole, Municipality, Appeal, Category, ActionPlan

    # Регистрируем blueprints
    from src.routes.appeals import appeals_bp
    from src.routes.export import export_bp
    from src.routes.auth import auth_bp
    
    app.register_blueprint(appeals_bp, url_prefix='/api')
    app.register_blueprint(export_bp, url_prefix='/api')
    app.register_blueprint(auth_bp, url_prefix='/api/auth')
    
    # Маршруты для статических файлов
    @app.route('/', defaults={'path': ''})
    @app.route('/<path:path>')
    def serve(path):
        static_folder_path = app.static_folder
        if static_folder_path is None:
            return "Static folder not configured", 404

        if path != "" and os.path.exists(os.path.join(static_folder_path, path)):
            return send_from_directory(static_folder_path, path)
        else:
            index_path = os.path.join(static_folder_path, 'index.html')
            if os.path.exists(index_path):
                return send_from_directory(static_folder_path, 'index.html')
            else:
                return "index.html not found", 404
    
    # Обработчики ошибок
    @app.errorhandler(404)
    def not_found(error):
        return jsonify({'error': 'Ресурс не найден'}), 404
    
    @app.errorhandler(500)
    def internal_error(error):
        return jsonify({'error': 'Внутренняя ошибка сервера'}), 500
    
    return app

def init_database_if_needed(app):
    """Инициализирует базу данных, если она не существует или пуста"""
    db_path = os.path.join(os.path.dirname(__file__), 'database', 'app.db')
    
    # Создаем директорию для базы данных
    os.makedirs(os.path.dirname(db_path), exist_ok=True)
    
    with app.app_context():
        # Импортируем модели
        from src.models.models import User, UserRole, Municipality, Appeal, Category, ActionPlan
        
        # Создаем таблицы
        db.create_all()
        
        # Проверяем, есть ли уже данные
        if Municipality.query.count() == 0:
            print("Инициализируем базу данных...")
            
            # Создаем муниципалитеты
            municipalities_data = [
                {'name': 'Раменское', 'code': 'ramenskoe', 'description': 'Городской округ Раменское'},
                {'name': 'Бронницы', 'code': 'bronnitsy', 'description': 'Городской округ Бронницы'},
                {'name': 'Жуковский', 'code': 'zhukovsky', 'description': 'Городской округ Жуковский'},
                {'name': 'Люберцы', 'code': 'lyubertsy', 'description': 'Городской округ Люберцы'}
            ]
            
            municipalities = []
            for mun_data in municipalities_data:
                municipality = Municipality(
                    name=mun_data['name'],
                    code=mun_data['code'],
                    description=mun_data['description']
                )
                db.session.add(municipality)
                municipalities.append(municipality)
            
            db.session.commit()
            
            # Создаем администратора
            admin = User(
                username='admin',
                email='admin@ai-doverie.ru',
                full_name='Системный администратор',
                role=UserRole.ADMIN
            )
            admin.set_password('admin123')
            db.session.add(admin)
            
            # Создаем пользователей для каждого муниципалитета
            for municipality in municipalities:
                user = User(
                    username=f'user_{municipality.code}',
                    email=f'{municipality.code}@ai-doverie.ru',
                    full_name=f'Пользователь {municipality.name}',
                    position='Специалист по работе с обращениями',
                    role=UserRole.MUNICIPALITY_USER,
                    municipality_id=municipality.id
                )
                user.set_password('password123')
                db.session.add(user)
            
            # Создаем категории
            categories_data = [
                {'name': 'Благоустройство', 'description': 'Вопросы благоустройства территории'},
                {'name': 'Окружающая среда', 'description': 'Экологические вопросы'},
                {'name': 'Доступность цифровых услуг', 'description': 'Цифровизация услуг'},
                {'name': 'Дороги', 'description': 'Дорожная инфраструктура'},
                {'name': 'Образование', 'description': 'Образовательные учреждения'},
                {'name': 'Культура', 'description': 'Культурные мероприятия'},
                {'name': 'Здравоохранение', 'description': 'Медицинские услуги'},
                {'name': 'Транспортное обслуживание', 'description': 'Общественный транспорт'},
                {'name': 'ЖКХ', 'description': 'Жилищно-коммунальное хозяйство'},
                {'name': 'Адаптация участников СВО', 'description': 'Поддержка участников СВО'},
                {'name': 'Политическое доверие', 'description': 'Доверие к власти'}
            ]
            
            for cat_data in categories_data:
                category = Category(
                    name=cat_data['name'],
                    description=cat_data['description']
                )
                db.session.add(category)
            
            db.session.commit()
            
            print("База данных инициализирована успешно!")
            print("\nДанные для входа:")
            print("Администратор: admin / admin123")
            print("Раменское: user_ramenskoe / password123")
            print("Бронницы: user_bronnitsy / password123")
            print("Жуковский: user_zhukovsky / password123")
            print("Люберцы: user_lyubertsy / password123")

if __name__ == '__main__':
    # Создаем и запускаем приложение
    app = create_app()
    
    # Инициализируем базу данных при необходимости
    init_database_if_needed(app)
    
    print("Запуск AI-ДОВЕРИЕ сервера...")
    print("Приложение доступно по адресу: http://localhost:5001")
    
    app.run(host='0.0.0.0', port=5001, debug=True)


