import requests
import json
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
from config import settings
import numpy as np

class WeatherService:
    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or settings.openweather_api_key
        self.base_url = "http://api.openweathermap.org/data/2.5"
    
    def get_current_weather(self, latitude: float, longitude: float) -> Dict:
        """Get current weather data for given coordinates"""
        if not self.api_key:
            return self._get_mock_weather_data(latitude, longitude)
        
        try:
            url = f"{self.base_url}/weather"
            params = {
                'lat': latitude,
                'lon': longitude,
                'appid': self.api_key,
                'units': 'metric'
            }
            
            response = requests.get(url, params=params, timeout=10)
            response.raise_for_status()
            
            data = response.json()
            
            return {
                'temperature': data['main']['temp'],
                'humidity': data['main']['humidity'],
                'precipitation': data.get('rain', {}).get('1h', 0) + data.get('snow', {}).get('1h', 0),
                'wind_speed': data['wind']['speed'],
                'pressure': data['main']['pressure'],
                'cloudiness': data['clouds']['all'],
                'timestamp': datetime.utcnow(),
                'location': {
                    'latitude': latitude,
                    'longitude': longitude,
                    'city': data.get('name', 'Unknown')
                }
            }
        except Exception as e:
            print(f"Error fetching weather data: {e}")
            return self._get_mock_weather_data(latitude, longitude)
    
    def get_weather_forecast(self, latitude: float, longitude: float, days: int = 7) -> List[Dict]:
        """Get weather forecast for given coordinates"""
        if not self.api_key:
            return self._get_mock_forecast_data(latitude, longitude, days)
        
        try:
            url = f"{self.base_url}/forecast"
            params = {
                'lat': latitude,
                'lon': longitude,
                'appid': self.api_key,
                'units': 'metric'
            }
            
            response = requests.get(url, params=params, timeout=10)
            response.raise_for_status()
            
            data = response.json()
            forecasts = []
            
            for item in data['list'][:days * 8]:  # 8 forecasts per day (3-hour intervals)
                forecasts.append({
                    'datetime': datetime.fromtimestamp(item['dt']),
                    'temperature': item['main']['temp'],
                    'humidity': item['main']['humidity'],
                    'precipitation': item.get('rain', {}).get('3h', 0) + item.get('snow', {}).get('3h', 0),
                    'wind_speed': item['wind']['speed'],
                    'pressure': item['main']['pressure'],
                    'cloudiness': item['clouds']['all']
                })
            
            return forecasts
        except Exception as e:
            print(f"Error fetching forecast data: {e}")
            return self._get_mock_forecast_data(latitude, longitude, days)
    
    def _get_mock_weather_data(self, latitude: float, longitude: float) -> Dict:
        """Generate mock weather data for testing"""
        # Simulate realistic weather patterns based on coordinates
        base_temp = 20 + (latitude * 0.3)  # Rough temperature estimation
        humidity = 60 + (longitude % 40)  # Simulate humidity variation
        
        return {
            'temperature': round(base_temp + np.random.normal(0, 5), 1),
            'humidity': round(humidity + np.random.normal(0, 15), 1),
            'precipitation': round(max(0, np.random.exponential(2)), 1),
            'wind_speed': round(max(0, np.random.exponential(3)), 1),
            'pressure': round(1013 + np.random.normal(0, 20), 1),
            'cloudiness': round(np.random.uniform(0, 100), 1),
            'timestamp': datetime.utcnow(),
            'location': {
                'latitude': latitude,
                'longitude': longitude,
                'city': 'Mock Location'
            }
        }
    
    def _get_mock_forecast_data(self, latitude: float, longitude: float, days: int) -> List[Dict]:
        """Generate mock forecast data for testing"""
        forecasts = []
        base_temp = 20 + (latitude * 0.3)
        
        for i in range(days * 8):
            dt = datetime.utcnow() + timedelta(hours=i * 3)
            temp_variation = np.sin(i * 0.5) * 5  # Daily temperature cycle
            
            forecasts.append({
                'datetime': dt,
                'temperature': round(base_temp + temp_variation + np.random.normal(0, 3), 1),
                'humidity': round(60 + np.random.normal(0, 20), 1),
                'precipitation': round(max(0, np.random.exponential(1.5)), 1),
                'wind_speed': round(max(0, np.random.exponential(2.5)), 1),
                'pressure': round(1013 + np.random.normal(0, 15), 1),
                'cloudiness': round(np.random.uniform(0, 100), 1)
            })
        
        return forecasts

class DiseaseRiskCalculator:
    def __init__(self):
        # Disease risk factors based on weather conditions
        self.risk_factors = {
            'temperature_ranges': {
                'fungal_diseases': (15, 25),  # Optimal temperature range for fungal diseases
                'bacterial_diseases': (20, 30),
                'viral_diseases': (15, 35)
            },
            'humidity_thresholds': {
                'high_risk': 80,  # High humidity increases disease risk
                'medium_risk': 60
            },
            'precipitation_thresholds': {
                'high_risk': 5,  # Heavy rain can spread diseases
                'medium_risk': 2
            }
        }
    
    def calculate_disease_risk(self, weather_data: Dict, disease_type: str = 'general') -> Dict:
        """Calculate disease risk based on weather conditions"""
        temp = weather_data['temperature']
        humidity = weather_data['humidity']
        precipitation = weather_data['precipitation']
        
        risk_score = 0
        risk_factors = []
        
        # Temperature-based risk
        temp_ranges = self.risk_factors['temperature_ranges']
        if disease_type in temp_ranges:
            min_temp, max_temp = temp_ranges[disease_type]
            if min_temp <= temp <= max_temp:
                risk_score += 30
                risk_factors.append(f"Optimal temperature range for {disease_type}")
        else:
            # General temperature risk
            if 18 <= temp <= 28:
                risk_score += 25
                risk_factors.append("Favorable temperature for disease development")
        
        # Humidity-based risk
        if humidity >= self.risk_factors['humidity_thresholds']['high_risk']:
            risk_score += 40
            risk_factors.append("High humidity promotes disease spread")
        elif humidity >= self.risk_factors['humidity_thresholds']['medium_risk']:
            risk_score += 20
            risk_factors.append("Moderate humidity may increase disease risk")
        
        # Precipitation-based risk
        if precipitation >= self.risk_factors['precipitation_thresholds']['high_risk']:
            risk_score += 25
            risk_factors.append("Heavy precipitation can spread diseases")
        elif precipitation >= self.risk_factors['precipitation_thresholds']['medium_risk']:
            risk_score += 15
            risk_factors.append("Moderate precipitation may increase disease risk")
        
        # Determine risk level
        if risk_score >= 70:
            risk_level = 'high'
        elif risk_score >= 40:
            risk_level = 'medium'
        else:
            risk_level = 'low'
        
        return {
            'risk_level': risk_level,
            'risk_score': min(risk_score, 100),
            'risk_factors': risk_factors,
            'weather_conditions': {
                'temperature': temp,
                'humidity': humidity,
                'precipitation': precipitation
            },
            'recommendations': self._get_recommendations(risk_level, risk_factors)
        }
    
    def _get_recommendations(self, risk_level: str, risk_factors: List[str]) -> List[str]:
        """Generate recommendations based on risk level"""
        recommendations = []
        
        if risk_level == 'high':
            recommendations.extend([
                "Monitor crops closely for disease symptoms",
                "Consider preventive fungicide application",
                "Improve air circulation around plants",
                "Remove infected plant material immediately"
            ])
        elif risk_level == 'medium':
            recommendations.extend([
                "Regular crop monitoring recommended",
                "Maintain proper plant spacing",
                "Ensure good drainage",
                "Consider preventive measures"
            ])
        else:
            recommendations.extend([
                "Continue regular monitoring",
                "Maintain good agricultural practices",
                "Watch for early signs of disease"
            ])
        
        return recommendations

# Global instances
weather_service = WeatherService()
risk_calculator = DiseaseRiskCalculator()
