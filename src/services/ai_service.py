import openai
import json

class AIService:
    def __init__(self, api_key):
        self.client = openai.OpenAI(api_key=api_key)

    def analyze_and_categorize_appeal(self, text_content, address=""):
        prompt = f"""Проанализируй следующее обращение и определи его категорию из списка: Благоустройство, Окружающая среда, Доступность цифровых услуг, Дороги, Образование, Культура, Здравоохранение, Транспортное обслуживание, ЖКХ, Адаптация участников СВО, Политическое доверие. Также выдели ключевые риски и тональность (позитивная, негативная, нейтральная). Если адрес указан, подтверди его или предложи уточнение. Формат ответа JSON: {{\"category\": \"<категория>\", \"risks\": \"<описание рисков>\", \"sentiment\": \"<тональность>\", \"address_info\": \"<информация об адресе>\"}}

Обращение: {text_content}
Адрес: {address}
"""
        
        try:
            response = self.client.chat.completions.create(
                model="gpt-4o",
                response_format={ "type": "json_object" },
                messages=[
                    {"role": "system", "content": "Ты - помощник, который анализирует обращения граждан и формирует структурированный JSON ответ."},
                    {"role": "user", "content": prompt}
                ]
            )
            return json.loads(response.choices[0].message.content)
        except Exception as e:
            print(f"Ошибка при анализе обращения: {e}")
            return {"category": "Неизвестно", "risks": "Не удалось проанализировать", "sentiment": "Неизвестно", "address_info": ""}

    def generate_action_plan(self, appeals_data, category, deputy_name):
        appeals_text = "\n".join([f"- {a['text_content']}" for a in appeals_data])
        prompt = f"""На основе следующих обращений граждан по категории \"{category}\" сформируй детальный план действий для заместителя главы \"{deputy_name}\" на ближайший месяц. План должен включать конкретные шаги, сроки выполнения и критерии успеха. Учти выявленные риски и предложи шаги по повышению доверия жителей, в том числе в медиаполе (публикации в социальных сетях), встречи с жителями и т.д. Формат ответа - связный текст.

Обращения:
{appeals_text}
"""
        try:
            response = self.client.chat.completions.create(
                model="gpt-4o",
                messages=[
                    {"role": "system", "content": "Ты - помощник, который генерирует планы действий для чиновников."},
                    {"role": "user", "content": prompt}
                ]
            )
            return response.choices[0].message.content
        except Exception as e:
            print(f"Ошибка при генерации плана действий: {e}")
            return "Не удалось сгенерировать план действий."

    def analyze_risks_and_sentiment(self, appeals_data):
        appeals_text = "\n".join([f"- {a['text_content']}" for a in appeals_data])
        prompt = f"""Проанализируй следующие обращения граждан и выяви основные риски, а также общую тональность (позитивная, негативная, нейтральная) по каждому обращению. Сформируй краткий отчет в виде связного текста.

Обращения:
{appeals_text}
"""
        try:
            response = self.client.chat.completions.create(
                model="gpt-4o",
                messages=[
                    {"role": "system", "content": "Ты - помощник, который анализирует риски и тональность обращений."},
                    {"role": "user", "content": prompt}
                ]
            )
            return response.choices[0].message.content
        except Exception as e:
            print(f"Ошибка при анализе рисков и тональности: {e}")
            return "Не удалось проанализировать риски и тональность."

    def generate_social_media_content(self, category, plan_content):
        prompt = f"""На основе плана действий по категории \"{category}\" сгенерируй несколько идей для публикаций в социальных сетях и тем для встреч с жителями, направленных на повышение доверия и информирование о проделанной работе. План действий: {plan_content}"""
        try:
            response = self.client.chat.completions.create(
                model="gpt-4o",
                messages=[
                    {"role": "system", "content": "Ты - помощник, который генерирует контент для социальных сетей."},
                    {"role": "user", "content": prompt}
                ]
            )
            return response.choices[0].message.content
        except Exception as e:
            print(f"Ошибка при генерации контента для соцсетей: {e}")
            return "Не удалось сгенерировать контент для соцсетей."


