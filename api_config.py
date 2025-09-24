"""
API Configuration for Plant Disease Detection Services
"""

import os
from typing import Dict, Optional

class APIConfig:
    """Configuration for external plant disease detection APIs"""
    
    def __init__(self):
        self.api_keys = {
            'plant_id': os.getenv('PLANT_ID_API_KEY', 'your_plant_id_api_key_here'),
            'roboflow': os.getenv('ROBOFLOW_API_KEY', 'your_roboflow_api_key_here'),
            'perenual': os.getenv('PERENUAL_API_KEY', 'your_perenual_api_key_here')
        }
        
        self.api_endpoints = {
            'plant_id': 'https://api.plant.id/v3/identification',
            'roboflow': 'https://detect.roboflow.com/plant-disease/1',
            'perenual': 'https://perenual.com/api/species-list'
        }
        
        self.api_limits = {
            'plant_id': {
                'free_tier': 500,  # requests per month
                'timeout': 30
            },
            'roboflow': {
                'free_tier': 1000,  # requests per month
                'timeout': 30
            },
            'perenual': {
                'free_tier': 10000,  # requests per month
                'timeout': 15
            }
        }
    
    def get_api_key(self, service: str) -> Optional[str]:
        """Get API key for a specific service"""
        return self.api_keys.get(service)
    
    def get_endpoint(self, service: str) -> Optional[str]:
        """Get API endpoint for a specific service"""
        return self.api_endpoints.get(service)
    
    def is_api_configured(self, service: str) -> bool:
        """Check if API key is configured for a service"""
        key = self.get_api_key(service)
        return key and key != f'your_{service}_api_key_here'
    
    def get_available_apis(self) -> Dict[str, bool]:
        """Get list of available APIs"""
        return {
            'plant_id': self.is_api_configured('plant_id'),
            'roboflow': self.is_api_configured('roboflow'),
            'perenual': self.is_api_configured('perenual')
        }

# Global API configuration instance
api_config = APIConfig()

# Instructions for getting free API keys
API_SETUP_INSTRUCTIONS = {
    'plant_id': {
        'url': 'https://web.plant.id/plant-identification-api/',
        'steps': [
            '1. Visit https://web.plant.id/plant-identification-api/',
            '2. Sign up for a free account',
            '3. Get your API key from the dashboard',
            '4. Set environment variable: export PLANT_ID_API_KEY="your_key_here"',
            '5. Free tier: 500 requests/month'
        ]
    },
    'roboflow': {
        'url': 'https://roboflow.com/',
        'steps': [
            '1. Visit https://roboflow.com/',
            '2. Sign up for a free account',
            '3. Create a plant disease detection project',
            '4. Get your API key from the project settings',
            '5. Set environment variable: export ROBOFLOW_API_KEY="your_key_here"',
            '6. Free tier: 1000 requests/month'
        ]
    },
    'perenual': {
        'url': 'https://perenual.com/docs/api',
        'steps': [
            '1. Visit https://perenual.com/docs/api',
            '2. Sign up for a free account',
            '3. Get your API key from the dashboard',
            '4. Set environment variable: export PERENUAL_API_KEY="your_key_here"',
            '5. Free tier: 10,000 requests/month'
        ]
    }
}
