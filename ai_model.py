import torch
import torch.nn as nn
import torchvision.transforms as transforms
from PIL import Image
import numpy as np
from typing import Dict, Tuple, Optional
import cv2
import requests
import json
import base64
from io import BytesIO
from api_config import api_config, API_SETUP_INSTRUCTIONS

# Disease classes for plant disease detection
DISEASE_CLASSES = [
    'Apple___Apple_scab',
    'Apple___Black_rot',
    'Apple___Cedar_apple_rust',
    'Apple___healthy',
    'Blueberry___healthy',
    'Cherry___healthy',
    'Cherry___Powdery_mildew',
    'Corn___Cercospora_leaf_spot',
    'Corn___Common_rust',
    'Corn___healthy',
    'Corn___Northern_Leaf_Blight',
    'Grape___Black_rot',
    'Grape___Esca',
    'Grape___healthy',
    'Grape___Leaf_blight',
    'Orange___Haunglongbing',
    'Peach___Bacterial_spot',
    'Peach___healthy',
    'Pepper,_bell___Bacterial_spot',
    'Pepper,_bell___healthy',
    'Potato___Early_blight',
    'Potato___healthy',
    'Potato___Late_blight',
    'Raspberry___healthy',
    'Soybean___healthy',
    'Squash___Powdery_mildew',
    'Strawberry___healthy',
    'Strawberry___Leaf_scorch',
    'Tomato___Bacterial_spot',
    'Tomato___Early_blight',
    'Tomato___healthy',
    'Tomato___Late_blight',
    'Tomato___Leaf_Mold',
    'Tomato___Septoria_leaf_spot',
    'Tomato___Spider_mites',
    'Tomato___Target_Spot',
    'Tomato___Yellow_Leaf_Curl_Virus'
]

class PlantDiseaseClassifier(nn.Module):
    def __init__(self, num_classes: int = len(DISEASE_CLASSES)):
        super(PlantDiseaseClassifier, self).__init__()
        # Using a pre-trained ResNet architecture
        self.backbone = nn.Sequential(
            nn.Conv2d(3, 64, kernel_size=7, stride=2, padding=3),
            nn.BatchNorm2d(64),
            nn.ReLU(inplace=True),
            nn.MaxPool2d(kernel_size=3, stride=2, padding=1),
            
            # ResNet blocks
            self._make_layer(64, 64, 2),
            self._make_layer(64, 128, 2, stride=2),
            self._make_layer(128, 256, 2, stride=2),
            self._make_layer(256, 512, 2, stride=2),
            
            nn.AdaptiveAvgPool2d((1, 1))
        )
        
        self.classifier = nn.Sequential(
            nn.Dropout(0.5),
            nn.Linear(512, 256),
            nn.ReLU(inplace=True),
            nn.Dropout(0.3),
            nn.Linear(256, num_classes)
        )
    
    def _make_layer(self, in_channels: int, out_channels: int, blocks: int, stride: int = 1):
        layers = []
        layers.append(ResidualBlock(in_channels, out_channels, stride))
        for _ in range(1, blocks):
            layers.append(ResidualBlock(out_channels, out_channels))
        return nn.Sequential(*layers)
    
    def forward(self, x):
        x = self.backbone(x)
        x = x.view(x.size(0), -1)
        x = self.classifier(x)
        return x

class ResidualBlock(nn.Module):
    def __init__(self, in_channels: int, out_channels: int, stride: int = 1):
        super(ResidualBlock, self).__init__()
        self.conv1 = nn.Conv2d(in_channels, out_channels, kernel_size=3, stride=stride, padding=1)
        self.bn1 = nn.BatchNorm2d(out_channels)
        self.conv2 = nn.Conv2d(out_channels, out_channels, kernel_size=3, padding=1)
        self.bn2 = nn.BatchNorm2d(out_channels)
        
        self.shortcut = nn.Sequential()
        if stride != 1 or in_channels != out_channels:
            self.shortcut = nn.Sequential(
                nn.Conv2d(in_channels, out_channels, kernel_size=1, stride=stride),
                nn.BatchNorm2d(out_channels)
            )
    
    def forward(self, x):
        residual = x
        out = torch.relu(self.bn1(self.conv1(x)))
        out = self.bn2(self.conv2(out))
        out += self.shortcut(residual)
        out = torch.relu(out)
        return out

class DiseasePredictor:
    def __init__(self, model_path: str = None, use_api: bool = True):
        self.use_api = use_api
        
        if not use_api:
            # Original PyTorch model setup
            self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
            self.model = PlantDiseaseClassifier(len(DISEASE_CLASSES))
            
            if model_path and torch.cuda.is_available():
                self.model.load_state_dict(torch.load(model_path))
            elif model_path:
                self.model.load_state_dict(torch.load(model_path, map_location='cpu'))
            else:
                # Initialize with random weights for demo purposes
                self.model.apply(self._init_weights)
            
            self.model.to(self.device)
            self.model.eval()
            
            # Image preprocessing transforms
            self.transform = transforms.Compose([
                transforms.Resize((224, 224)),
                transforms.ToTensor(),
                transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225])
            ])
        
        # API configurations from api_config
        self.plant_id_api_key = api_config.get_api_key('plant_id')
        self.roboflow_api_key = api_config.get_api_key('roboflow')
    
    def _init_weights(self, m):
        if isinstance(m, nn.Conv2d):
            nn.init.kaiming_normal_(m.weight, mode='fan_out', nonlinearity='relu')
        elif isinstance(m, nn.BatchNorm2d):
            nn.init.constant_(m.weight, 1)
            nn.init.constant_(m.bias, 0)
        elif isinstance(m, nn.Linear):
            nn.init.normal_(m.weight, 0, 0.01)
            nn.init.constant_(m.bias, 0)
    
    def preprocess_image(self, image_path: str) -> torch.Tensor:
        """Preprocess image for model input"""
        try:
            # Load and preprocess image
            image = Image.open(image_path).convert('RGB')
            
            # Apply transformations
            image_tensor = self.transform(image)
            image_tensor = image_tensor.unsqueeze(0)  # Add batch dimension
            
            return image_tensor.to(self.device)
        except Exception as e:
            raise ValueError(f"Error preprocessing image: {str(e)}")
    
    def predict(self, image_path: str) -> Dict[str, any]:
        """Predict plant disease from image"""
        try:
            if self.use_api:
                return self._predict_with_api(image_path)
            else:
                return self._predict_with_model(image_path)
        except Exception as e:
            # Fallback to demo prediction if API fails
            return self._fallback_prediction(image_path, str(e))
    
    def _predict_with_api(self, image_path: str) -> Dict[str, any]:
        """Use external APIs for plant disease prediction"""
        # Try Plant.id API first
        try:
            result = self._predict_with_plant_id(image_path)
            if result:
                return result
        except Exception as e:
            print(f"Plant.id API failed: {e}")
        
        # Fallback to Roboflow API
        try:
            result = self._predict_with_roboflow(image_path)
            if result:
                return result
        except Exception as e:
            print(f"Roboflow API failed: {e}")
        
        # If all APIs fail, use fallback
        raise Exception("All API services failed")
    
    def _predict_with_plant_id(self, image_path: str) -> Optional[Dict[str, any]]:
        """Use Plant.id API for disease detection"""
        try:
            # Encode image to base64
            with open(image_path, "rb") as image_file:
                image_base64 = base64.b64encode(image_file.read()).decode('utf-8')
            
            # Plant.id API endpoint (free tier)
            url = "https://api.plant.id/v3/identification"
            headers = {
                "Api-Key": self.plant_id_api_key,
                "Content-Type": "application/json"
            }
            
            payload = {
                "images": [f"data:image/jpeg;base64,{image_base64}"],
                "modifiers": ["crops", "diseases"],
                "plant_details": ["common_names", "url", "name_authority", "wiki_description"]
            }
            
            response = requests.post(url, headers=headers, json=payload, timeout=30)
            
            if response.status_code == 200:
                data = response.json()
                
                if data.get('suggestions') and len(data['suggestions']) > 0:
                    suggestion = data['suggestions'][0]
                    
                    # Extract disease information
                    diseases = suggestion.get('diseases', [])
                    if diseases:
                        disease = diseases[0]
                        return {
                            'predicted_disease': disease.get('name', 'Unknown Disease'),
                            'confidence_score': suggestion.get('probability', 0.0),
                            'top5_predictions': [{
                                'disease': disease.get('name', 'Unknown'),
                                'confidence': suggestion.get('probability', 0.0)
                            }],
                            'is_healthy': 'healthy' in disease.get('name', '').lower(),
                            'severity': self._calculate_severity(suggestion.get('probability', 0.0), disease.get('name', '')),
                            'api_source': 'Plant.id'
                        }
                    else:
                        # Plant identification without disease
                        plant_name = suggestion.get('plant_name', 'Unknown Plant')
                        return {
                            'predicted_disease': f"{plant_name} (Healthy)",
                            'confidence_score': suggestion.get('probability', 0.0),
                            'top5_predictions': [{
                                'disease': f"{plant_name} (Healthy)",
                                'confidence': suggestion.get('probability', 0.0)
                            }],
                            'is_healthy': True,
                            'severity': 'none',
                            'api_source': 'Plant.id'
                        }
            
            return None
            
        except Exception as e:
            print(f"Plant.id API error: {e}")
            return None
    
    def _predict_with_roboflow(self, image_path: str) -> Optional[Dict[str, any]]:
        """Use Roboflow API for disease detection"""
        try:
            # Roboflow API endpoint (you'll need to replace with actual endpoint)
            url = "https://detect.roboflow.com/plant-disease/1"  # Replace with your model endpoint
            headers = {
                "Authorization": f"Bearer {self.roboflow_api_key}"
            }
            
            with open(image_path, "rb") as image_file:
                files = {"file": image_file}
                response = requests.post(url, headers=headers, files=files, timeout=30)
            
            if response.status_code == 200:
                data = response.json()
                
                if data.get('predictions') and len(data['predictions']) > 0:
                    prediction = data['predictions'][0]
                    
                    return {
                        'predicted_disease': prediction.get('class', 'Unknown Disease'),
                        'confidence_score': prediction.get('confidence', 0.0),
                        'top5_predictions': [{
                            'disease': prediction.get('class', 'Unknown'),
                            'confidence': prediction.get('confidence', 0.0)
                        }],
                        'is_healthy': 'healthy' in prediction.get('class', '').lower(),
                        'severity': self._calculate_severity(prediction.get('confidence', 0.0), prediction.get('class', '')),
                        'api_source': 'Roboflow'
                    }
            
            return None
            
        except Exception as e:
            print(f"Roboflow API error: {e}")
            return None
    
    def _predict_with_model(self, image_path: str) -> Dict[str, any]:
        """Original PyTorch model prediction"""
        # Preprocess image
        image_tensor = self.preprocess_image(image_path)
        
        # Make prediction
        with torch.no_grad():
            outputs = self.model(image_tensor)
            probabilities = torch.nn.functional.softmax(outputs[0], dim=0)
            confidence, predicted_idx = torch.max(probabilities, 0)
            
            predicted_disease = DISEASE_CLASSES[predicted_idx.item()]
            confidence_score = confidence.item()
        
        # Get top 5 predictions
        top5_probs, top5_indices = torch.topk(probabilities, 5)
        top5_predictions = [
            {
                'disease': DISEASE_CLASSES[idx.item()],
                'confidence': prob.item()
            }
            for idx, prob in zip(top5_indices, top5_probs)
        ]
        
        return {
            'predicted_disease': predicted_disease,
            'confidence_score': confidence_score,
            'top5_predictions': top5_predictions,
            'is_healthy': 'healthy' in predicted_disease.lower(),
            'severity': self._calculate_severity(confidence_score, predicted_disease),
            'api_source': 'PyTorch Model'
        }
    
    def _fallback_prediction(self, image_path: str, error_msg: str) -> Dict[str, any]:
        """Fallback prediction when APIs fail"""
        # Simple demo prediction based on image characteristics
        try:
            image = Image.open(image_path).convert('RGB')
            # Simple heuristic based on image colors
            np_image = np.array(image)
            avg_color = np.mean(np_image, axis=(0, 1))
            
            # Basic color-based "prediction" for demo
            if avg_color[1] > 100:  # Green color indicates healthy
                predicted_disease = "Plant___healthy"
                confidence = 0.75
            else:
                predicted_disease = "Plant___diseased"
                confidence = 0.65
            
            return {
                'predicted_disease': predicted_disease,
                'confidence_score': confidence,
                'top5_predictions': [{
                    'disease': predicted_disease,
                    'confidence': confidence
                }],
                'is_healthy': 'healthy' in predicted_disease.lower(),
                'severity': self._calculate_severity(confidence, predicted_disease),
                'api_source': 'Fallback Demo',
                'error_note': f"API failed ({error_msg[:50]}...), using fallback"
            }
        except:
            # Ultimate fallback
            return {
                'predicted_disease': "Plant___healthy",
                'confidence_score': 0.5,
                'top5_predictions': [{
                    'disease': "Plant___healthy",
                    'confidence': 0.5
                }],
                'is_healthy': True,
                'severity': 'none',
                'api_source': 'Emergency Fallback',
                'error_note': "All prediction methods failed"
            }
    
    def _calculate_severity(self, confidence: float, disease: str) -> str:
        """Calculate disease severity based on confidence and type"""
        if 'healthy' in disease.lower():
            return 'none'
        
        if confidence > 0.9:
            return 'high'
        elif confidence > 0.7:
            return 'medium'
        else:
            return 'low'

# Global predictor instance - using APIs by default
disease_predictor = DiseasePredictor(use_api=True)
