# 🌱 AI Crop Disease Tracker

An intelligent agricultural application that combines computer vision, geospatial analysis, and climate forecasting to help farmers detect plant diseases, track outbreaks, and predict disease spread patterns.

## 🚀 Features

### 🔍 Plant Disease Detection
- **AI-Powered Image Analysis**: Upload plant images for instant disease diagnosis using deep learning
- **High Accuracy Classification**: Supports 38 different plant diseases and healthy plant identification
- **Confidence Scoring**: Provides confidence levels for each prediction
- **Severity Assessment**: Evaluates disease severity based on visual symptoms

### 🗺️ Geo-Tagged Outbreak Visualization
- **Interactive Maps**: Visualize disease outbreaks on interactive world maps
- **Location Tracking**: Track disease reports with precise GPS coordinates
- **Outbreak Patterns**: Identify disease spread patterns across regions
- **Real-time Updates**: Live updates of new disease reports

### 🌤️ Climate-Based Forecasting
- **Weather Integration**: Real-time weather data integration
- **Disease Risk Assessment**: Calculate disease risk based on weather conditions
- **7-Day Forecasts**: Predict disease risk for the next week
- **Smart Recommendations**: Get actionable advice based on risk levels

## 🛠️ Technology Stack

- **Backend**: FastAPI (Python)
- **AI/ML**: PyTorch, TensorFlow, OpenCV
- **Database**: SQLAlchemy with PostgreSQL/SQLite
- **Frontend**: HTML5, CSS3, JavaScript, Bootstrap, Leaflet.js
- **Geospatial**: Folium, GeoPandas
- **Weather**: OpenWeatherMap API
- **Deployment**: Docker, Docker Compose

## 📦 Installation

### Prerequisites
- Python 3.9+
- Docker and Docker Compose (optional)
- OpenWeatherMap API key (optional, for real weather data)

### Quick Start with Docker

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd AICropDiseaseTracker
   ```

2. **Run with Docker Compose**
   ```bash
   docker-compose up -d
   ```

3. **Access the application**
   - Open your browser and go to `http://localhost:8000`
   - Upload plant images and start analyzing!

### Manual Installation

1. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

2. **Set up environment variables** (optional)
   ```bash
   cp .env.example .env
   # Edit .env with your API keys and settings
   ```

3. **Run the application**
   ```bash
   python run.py
   ```

## 🎯 Usage

### 1. Upload Plant Images
- Click "Choose File" or drag and drop plant images
- Supported formats: JPG, PNG, JPEG (max 10MB)
- Add GPS coordinates for location-based analysis

### 2. Analyze Disease
- Click "Analyze Image" to get instant results
- View disease classification with confidence scores
- Check weather conditions and risk assessment

### 3. Explore Maps
- View disease outbreaks on the interactive map
- Click markers for detailed information
- Track disease spread patterns

### 4. Get Forecasts
- Access 7-day disease risk forecasts
- Receive weather-based recommendations
- Plan preventive measures

## 🔧 API Endpoints

### Core Endpoints
- `POST /analyze` - Upload and analyze plant images
- `GET /reports` - Get all disease reports
- `GET /forecast/{lat}/{lon}` - Get disease risk forecast
- `GET /health` - Health check endpoint

### Example API Usage
```python
import requests

# Analyze an image
with open('plant_image.jpg', 'rb') as f:
    response = requests.post(
        'http://localhost:8000/analyze',
        files={'file': f},
        data={'latitude': 40.7128, 'longitude': -74.0060}
    )
    result = response.json()
    print(f"Disease: {result['prediction']['predicted_disease']}")
    print(f"Confidence: {result['prediction']['confidence_score']}")
```

## 🌍 Supported Plant Diseases

The system can detect diseases in:
- **Fruits**: Apple, Blueberry, Cherry, Grape, Orange, Peach, Raspberry, Strawberry
- **Vegetables**: Corn, Pepper, Potato, Squash, Tomato
- **Legumes**: Soybean

Common diseases include:
- Bacterial spots and blights
- Fungal diseases (rust, mildew, scab)
- Viral infections
- Healthy plant identification

## 📊 Data Models

### Disease Report
- Image path and metadata
- Predicted disease and confidence
- GPS coordinates and location name
- Timestamp and verification status

### Weather Data
- Temperature, humidity, precipitation
- Wind speed and atmospheric pressure
- Location and timestamp

### Disease Forecast
- Risk level (low/medium/high)
- Confidence score and factors
- Weather-based predictions

## 🔒 Security Features

- File type validation
- File size limits (10MB max)
- Input sanitization
- CORS protection
- Error handling

## 🚀 Deployment

### Production Deployment
1. Set up a PostgreSQL database
2. Configure environment variables
3. Use a production WSGI server like Gunicorn
4. Set up reverse proxy with Nginx
5. Enable HTTPS with SSL certificates

### Environment Variables
```bash
DATABASE_URL=postgresql://user:pass@localhost/dbname
SECRET_KEY=your-secret-key
OPENWEATHER_API_KEY=your-api-key
DEBUG=False
```

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests if applicable
5. Submit a pull request

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 🙏 Acknowledgments

- Plant disease dataset from PlantVillage
- OpenWeatherMap for weather data
- Leaflet.js for interactive maps
- Bootstrap for UI components

## 📞 Support

For support and questions:
- Create an issue on GitHub
- Check the documentation
- Review the API endpoints

---

**Built with ❤️ for sustainable agriculture**