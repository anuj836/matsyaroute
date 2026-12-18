import requests
from datetime import datetime, date, timedelta
from models.database import db, WeatherData
import numpy as np


class WeatherService:
    """Fetches weather and marine data from Open-Meteo APIs."""
    
    WEATHER_API = 'https://api.open-meteo.com/v1/forecast'
    MARINE_API = 'https://marine-api.open-meteo.com/v1/marine'
    
    @staticmethod
    def fetch_weather(lat=19.9833, lng=72.7333, days=3):
        """Fetch weather forecast for coastal location."""
        try:
            params = {
                'latitude': lat,
                'longitude': lng,
                'daily': 'temperature_2m_max,temperature_2m_min,precipitation_sum,wind_speed_10m_max,wind_direction_10m_dominant',
                'hourly': 'relative_humidity_2m',
                'timezone': 'Asia/Kolkata',
                'forecast_days': days
            }
            resp = requests.get(WeatherService.WEATHER_API, params=params, timeout=10)
            if resp.status_code == 200:
                return resp.json()
        except Exception as e:
            print(f"Weather API error: {e}")
        
        # Return simulated data if API fails
        return WeatherService._simulated_weather(days)
    
    @staticmethod
    def fetch_marine(lat=19.9833, lng=72.7333, days=3):
        """Fetch marine forecast (wave height, etc.)."""
        try:
            params = {
                'latitude': lat,
                'longitude': lng,
                'daily': 'wave_height_max,wave_direction_dominant,wave_period_max',
                'timezone': 'Asia/Kolkata',
                'forecast_days': days
            }
            resp = requests.get(WeatherService.MARINE_API, params=params, timeout=10)
            if resp.status_code == 200:
                return resp.json()
        except Exception as e:
            print(f"Marine API error: {e}")
        
        return WeatherService._simulated_marine(days)
    
    @staticmethod
    def get_current_conditions(lat=19.9833, lng=72.7333):
        """Get current weather + marine conditions combined."""
        weather = WeatherService.fetch_weather(lat, lng, 1)
        marine = WeatherService.fetch_marine(lat, lng, 1)
        
        today = date.today()
        month = today.month
        
        # Extract from API response or simulated data
        if 'daily' in weather:
            daily = weather['daily']
            temp = (daily.get('temperature_2m_max', [30])[0] + daily.get('temperature_2m_min', [22])[0]) / 2
            wind_speed = daily.get('wind_speed_10m_max', [10])[0]
            wind_direction = daily.get('wind_direction_10m_dominant', [180])[0]
        else:
            temp = weather.get('temperature', 28)
            wind_speed = weather.get('wind_speed', 10)
            wind_direction = weather.get('wind_direction', 180)
        
        if 'daily' in marine:
            wave_height = marine['daily'].get('wave_height_max', [1.0])[0]
        else:
            wave_height = marine.get('wave_height', 1.0)
        
        # Approximate humidity
        humidity = 60 + 25 * np.sin(2 * np.pi * (month - 7) / 12)
        
        # Approximate tide level (simplified lunar calculation)
        lunar_day = (today.toordinal() % 30) / 29.5
        moon_phase = np.sin(2 * np.pi * lunar_day)
        tide_level = 2.0 + 1.5 * moon_phase
        
        # Determine conditions string
        if wind_speed > 20 or wave_height > 3:
            conditions = 'Rough'
        elif wind_speed > 15 or wave_height > 2:
            conditions = 'Moderate'
        elif month in [6, 7, 8, 9]:
            conditions = 'Monsoon'
        else:
            conditions = 'Clear'
        
        return {
            'month': month,
            'temperature': round(temp, 1),
            'humidity': round(humidity, 1),
            'wind_speed': round(wind_speed, 1),
            'wind_direction': round(wind_direction, 1),
            'wave_height': round(wave_height, 2) if wave_height else 1.0,
            'tide_level': round(tide_level, 2),
            'moon_phase': round(moon_phase, 3),
            'conditions': conditions,
            'date': today.isoformat(),
            'location': f'{lat}, {lng}'
        }
    
    @staticmethod
    def save_weather_data(location, weather_dict):
        """Save weather data to database."""
        wd = WeatherData(
            location=location,
            date=date.today(),
            temperature=weather_dict.get('temperature'),
            humidity=weather_dict.get('humidity'),
            wind_speed=weather_dict.get('wind_speed'),
            wind_direction=weather_dict.get('wind_direction'),
            wave_height=weather_dict.get('wave_height'),
            tide_level=weather_dict.get('tide_level'),
            conditions=weather_dict.get('conditions')
        )
        db.session.add(wd)
        db.session.commit()
        return wd
    
    @staticmethod
    def _simulated_weather(days):
        """Generate simulated weather when API is unavailable."""
        month = datetime.now().month
        return {
            'temperature': round(25 + 8 * np.sin(2 * np.pi * (month - 4) / 12) + np.random.normal(0, 1), 1),
            'wind_speed': round(8 + 6 * np.sin(2 * np.pi * (month - 6) / 12) + np.random.normal(0, 1), 1),
            'wind_direction': round(np.random.uniform(0, 360), 1),
            'humidity': round(60 + 25 * np.sin(2 * np.pi * (month - 7) / 12) + np.random.normal(0, 3), 1),
        }
    
    @staticmethod
    def _simulated_marine(days):
        """Generate simulated marine data when API is unavailable."""
        month = datetime.now().month
        return {
            'wave_height': round(max(0.2, 0.5 + 1.5 * np.sin(2 * np.pi * (month - 7) / 12) + np.random.normal(0, 0.2)), 2),
        }
