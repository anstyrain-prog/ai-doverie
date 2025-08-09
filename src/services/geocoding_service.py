import requests

class GeocodingService:
    def __init__(self):
        # Можно использовать различные API для геокодирования, например, OpenStreetMap Nominatim, Google Geocoding API и т.д.
        # Для простоты пока используем заглушку или OpenStreetMap Nominatim (без ключа, с ограничениями)
        self.base_url = "https://nominatim.openstreetmap.org/search"

    def get_coordinates(self, address):
        try:
            params = {
                "q": address,
                "format": "json",
                "limit": 1
            }
            response = requests.get(self.base_url, params=params)
            response.raise_for_status()  # Вызовет исключение для ошибок HTTP
            data = response.json()
            
            if data and len(data) > 0:
                lat = float(data[0]["lat"])
                lon = float(data[0]["lon"])
                return lat, lon
            else:
                return None, None
        except requests.exceptions.RequestException as e:
            print(f"Ошибка при геокодировании адреса {address}: {e}")
            return None, None
        except Exception as e:
            print(f"Неизвестная ошибка при геокодировании: {e}")
            return None, None


