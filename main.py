from fastapi import FastAPI, File, UploadFile, Depends, HTTPException, Form
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse, JSONResponse
from sqlalchemy.orm import Session
from typing import Optional, List
import os
import shutil
from datetime import datetime
import json

from database import get_db, create_tables, DiseaseReport, WeatherData, DiseaseForecast
from ai_model import disease_predictor
from weather_service import weather_service, risk_calculator
from config import settings

# Create FastAPI app
app = FastAPI(
    title="AI Crop Disease Tracker",
    description="Plant disease detection, geo-tagged outbreak visualization, and climate-based forecasting",
    version="1.0.0"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Create upload directory
os.makedirs(settings.upload_dir, exist_ok=True)

# Mount static files
app.mount("/static", StaticFiles(directory="static"), name="static")

# Initialize database tables
create_tables()

@app.get("/test", response_class=HTMLResponse)
async def test_upload():
    """Serve the test upload page"""
    with open("test_upload.html", "r") as f:
        return f.read()

@app.get("/debug", response_class=HTMLResponse)
async def debug_upload():
    """Serve the debug upload page"""
    with open("debug_upload.html", "r") as f:
        return f.read()

@app.get("/", response_class=HTMLResponse)
async def root():
    """Serve the main HTML page"""
    return """
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>AI Crop Disease Tracker</title>
        <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.1.3/dist/css/bootstrap.min.css" rel="stylesheet">
        <link href="https://unpkg.com/leaflet@1.7.1/dist/leaflet.css" rel="stylesheet">
        <style>
            .hero-section {
                background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                color: white;
                padding: 4rem 0;
            }
            .feature-card {
                transition: transform 0.3s ease;
                border: none;
                box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1);
            }
            .feature-card:hover {
                transform: translateY(-5px);
            }
            .upload-area {
                border: 2px dashed #dee2e6;
                border-radius: 10px;
                padding: 2rem;
                text-align: center;
                transition: border-color 0.3s ease;
            }
            .upload-area:hover {
                border-color: #667eea;
            }
            .upload-area.dragover {
                border-color: #667eea;
                background-color: rgba(102, 126, 234, 0.1);
            }
            #map {
                height: 400px;
                border-radius: 10px;
            }
            .result-card {
                background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%);
                color: white;
                border-radius: 15px;
            }
        </style>
    </head>
    <body>
        <!-- Navigation -->
        <nav class="navbar navbar-expand-lg navbar-dark bg-dark">
            <div class="container">
                <a class="navbar-brand" href="#">🌱 AI Crop Disease Tracker</a>
                <div class="navbar-nav ms-auto">
                    <a class="nav-link" href="#upload">Upload</a>
                    <a class="nav-link" href="#map">Map</a>
                    <a class="nav-link" href="#reports">Reports</a>
                </div>
            </div>
        </nav>

        <!-- Hero Section -->
        <section class="hero-section">
            <div class="container text-center">
                <h1 class="display-4 fw-bold mb-4">AI-Powered Crop Disease Detection</h1>
                <p class="lead mb-4">Upload plant images for instant disease diagnosis, track outbreaks on interactive maps, and get climate-based disease forecasting.</p>
                <a href="#upload" class="btn btn-light btn-lg">Get Started</a>
            </div>
        </section>

        <!-- Features Section -->
        <section class="py-5">
            <div class="container">
                <h2 class="text-center mb-5">Key Features</h2>
                <div class="row">
                    <div class="col-md-4 mb-4">
                        <div class="card feature-card h-100">
                            <div class="card-body text-center">
                                <div class="mb-3">
                                    <i class="fas fa-camera fa-3x text-primary"></i>
                                </div>
                                <h5 class="card-title">Image Analysis</h5>
                                <p class="card-text">Upload plant images for AI-powered disease detection with high accuracy.</p>
                            </div>
                        </div>
                    </div>
                    <div class="col-md-4 mb-4">
                        <div class="card feature-card h-100">
                            <div class="card-body text-center">
                                <div class="mb-3">
                                    <i class="fas fa-map-marked-alt fa-3x text-success"></i>
                                </div>
                                <h5 class="card-title">Geo-Tagged Visualization</h5>
                                <p class="card-text">Track disease outbreaks on interactive maps with location-based insights.</p>
                            </div>
                        </div>
                    </div>
                    <div class="col-md-4 mb-4">
                        <div class="card feature-card h-100">
                            <div class="card-body text-center">
                                <div class="mb-3">
                                    <i class="fas fa-cloud-sun fa-3x text-warning"></i>
                                </div>
                                <h5 class="card-title">Climate Forecasting</h5>
                                <p class="card-text">Get disease risk predictions based on weather conditions and climate data.</p>
                            </div>
                        </div>
                    </div>
                </div>
            </div>
        </section>

        <!-- Upload Section -->
        <section id="upload" class="py-5 bg-light">
            <div class="container">
                <h2 class="text-center mb-5">Upload Plant Image</h2>
                <div class="row justify-content-center">
                    <div class="col-md-8">
                        <div class="upload-area" id="uploadArea">
                            <i class="fas fa-cloud-upload-alt fa-3x text-muted mb-3"></i>
                            <h5>Drag & Drop or Click to Upload</h5>
                            <p class="text-muted">Supported formats: JPG, PNG, JPEG (Max 10MB)</p>
                            <input type="file" id="fileInput" accept="image/*" style="display: none;">
                            <button class="btn btn-primary" onclick="document.getElementById('fileInput').click()">Choose File</button>
                            <div id="fileInfo" class="mt-2" style="display: none;">
                                <small class="text-success">File selected: <span id="fileName"></span></small>
                            </div>
                        </div>
                        
                        <!-- Location Input -->
                        <div class="row mt-4">
                            <div class="col-12 mb-3">
                                <div class="d-flex justify-content-between align-items-center">
                                    <h6 class="mb-0">📍 Location (Optional)</h6>
                                    <div>
                                        <button type="button" class="btn btn-sm btn-outline-primary" id="getLocationBtn">
                                            <i class="fas fa-crosshairs"></i> Auto-detect
                                        </button>
                                        <button type="button" class="btn btn-sm btn-outline-secondary" id="clearLocationBtn">
                                            <i class="fas fa-times"></i> Clear
                                        </button>
                                    </div>
                                </div>
                                <small class="text-muted">Add location for weather data and risk assessment</small>
                            </div>
                            <div class="col-md-6">
                                <label for="latitude" class="form-label">Latitude</label>
                                <input type="number" class="form-control" id="latitude" step="any" placeholder="e.g., 40.7128">
                            </div>
                            <div class="col-md-6">
                                <label for="longitude" class="form-label">Longitude</label>
                                <input type="number" class="form-control" id="longitude" step="any" placeholder="e.g., -74.0060">
                            </div>
                        </div>
                        
                        <!-- Location Status -->
                        <div id="locationStatus" class="mt-2" style="display: none;">
                            <small class="text-muted"></small>
                        </div>
                        
                        <div class="text-center mt-4">
                            <button class="btn btn-success btn-lg" id="analyzeBtn" disabled>Analyze Image</button>
                        </div>
                    </div>
                </div>
                
                <!-- Results -->
                <div id="results" class="mt-5" style="display: none;">
                    <div class="row">
                        <div class="col-md-6">
                            <div class="card result-card">
                                <div class="card-body">
                                    <h5 class="card-title">Disease Analysis</h5>
                                    <div id="diseaseResult"></div>
                                </div>
                            </div>
                        </div>
                        <div class="col-md-6">
                            <div class="card">
                                <div class="card-body">
                                    <h5 class="card-title">Weather & Risk Assessment</h5>
                                    <div id="weatherResult"></div>
                                </div>
                            </div>
                        </div>
                    </div>
                </div>
            </div>
        </section>

        <!-- Map Section -->
        <section id="map" class="py-5">
            <div class="container">
                <h2 class="text-center mb-5">Disease Outbreak Map</h2>
                <div id="map"></div>
            </div>
        </section>

        <!-- Reports Section -->
        <section id="reports" class="py-5 bg-light">
            <div class="container">
                <h2 class="text-center mb-5">Recent Reports</h2>
                <div id="reportsList" class="row">
                    <!-- Reports will be loaded here -->
                </div>
            </div>
        </section>

        <!-- Scripts -->
        <script src="https://cdn.jsdelivr.net/npm/bootstrap@5.1.3/dist/js/bootstrap.bundle.min.js"></script>
        <script src="https://unpkg.com/leaflet@1.7.1/dist/leaflet.js"></script>
        <link href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.0.0/css/all.min.css" rel="stylesheet">
        
        <script>
            let map;
            let markers = [];
            
            // Initialize map
            function initMap() {
                map = L.map('map').setView([20.0, 0.0], 2);
                L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png').addTo(map);
                loadReports();
            }
            
            // File upload handling
            const uploadArea = document.getElementById('uploadArea');
            const fileInput = document.getElementById('fileInput');
            const analyzeBtn = document.getElementById('analyzeBtn');
            const results = document.getElementById('results');
            
            // Location handling
            const getLocationBtn = document.getElementById('getLocationBtn');
            const clearLocationBtn = document.getElementById('clearLocationBtn');
            const locationStatus = document.getElementById('locationStatus');
            const latitudeInput = document.getElementById('latitude');
            const longitudeInput = document.getElementById('longitude');
            
            // Make upload area clickable
            uploadArea.addEventListener('click', (e) => {
                if (e.target !== fileInput) {
                    fileInput.click();
                }
            });
            
            uploadArea.addEventListener('dragover', (e) => {
                e.preventDefault();
                uploadArea.classList.add('dragover');
            });
            
            uploadArea.addEventListener('dragleave', () => {
                uploadArea.classList.remove('dragover');
            });
            
            uploadArea.addEventListener('drop', (e) => {
                e.preventDefault();
                uploadArea.classList.remove('dragover');
                const files = e.dataTransfer.files;
                if (files.length > 0) {
                    fileInput.files = files;
                    updateAnalyzeButton();
                }
            });
            
            fileInput.addEventListener('change', updateAnalyzeButton);
            
            // Location button event listeners
            getLocationBtn.addEventListener('click', getCurrentLocation);
            clearLocationBtn.addEventListener('click', clearLocation);
            
            function updateAnalyzeButton() {
                const file = fileInput.files[0];
                const fileInfo = document.getElementById('fileInfo');
                const fileName = document.getElementById('fileName');
                
                if (file) {
                    analyzeBtn.disabled = false;
                    fileInfo.style.display = 'block';
                    fileName.textContent = file.name + ' (' + (file.size / 1024 / 1024).toFixed(2) + ' MB)';
                    console.log('File selected:', file.name, 'Size:', file.size);
                } else {
                    analyzeBtn.disabled = true;
                    fileInfo.style.display = 'none';
                }
            }
            
            function getCurrentLocation() {
                if (!navigator.geolocation) {
                    showLocationStatus('Geolocation is not supported by this browser.', 'error');
                    return;
                }
                
                showLocationStatus('Detecting location...', 'info');
                getLocationBtn.disabled = true;
                getLocationBtn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Detecting...';
                
                const options = {
                    enableHighAccuracy: true,
                    timeout: 10000,
                    maximumAge: 300000 // 5 minutes
                };
                
                navigator.geolocation.getCurrentPosition(
                    function(position) {
                        const lat = position.coords.latitude;
                        const lng = position.coords.longitude;
                        
                        latitudeInput.value = lat.toFixed(6);
                        longitudeInput.value = lng.toFixed(6);
                        
                        showLocationStatus(`📍 Location detected: ${lat.toFixed(4)}, ${lng.toFixed(4)}`, 'success');
                        
                        // Try to get city name using reverse geocoding
                        getCityName(lat, lng);
                        
                        getLocationBtn.disabled = false;
                        getLocationBtn.innerHTML = '<i class="fas fa-crosshairs"></i> Auto-detect';
                    },
                    function(error) {
                        let errorMessage = 'Location detection failed. ';
                        switch(error.code) {
                            case error.PERMISSION_DENIED:
                                errorMessage += 'Please allow location access and try again.';
                                break;
                            case error.POSITION_UNAVAILABLE:
                                errorMessage += 'Location information is unavailable.';
                                break;
                            case error.TIMEOUT:
                                errorMessage += 'Location request timed out.';
                                break;
                            default:
                                errorMessage += 'An unknown error occurred.';
                                break;
                        }
                        showLocationStatus(errorMessage, 'error');
                        
                        getLocationBtn.disabled = false;
                        getLocationBtn.innerHTML = '<i class="fas fa-crosshairs"></i> Auto-detect';
                    },
                    options
                );
            }
            
            function getCityName(lat, lng) {
                // Simple reverse geocoding using a free service
                fetch(`https://api.bigdatacloud.net/data/reverse-geocode-client?latitude=${lat}&longitude=${lng}&localityLanguage=en`)
                    .then(response => response.json())
                    .then(data => {
                        if (data.city) {
                            const locationText = `${data.city}, ${data.principalSubdivision || data.countryName}`;
                            showLocationStatus(`📍 ${locationText} (${lat.toFixed(4)}, ${lng.toFixed(4)})`, 'success');
                        }
                    })
                    .catch(error => {
                        console.log('Could not get city name:', error);
                    });
            }
            
            function clearLocation() {
                latitudeInput.value = '';
                longitudeInput.value = '';
                locationStatus.style.display = 'none';
                showLocationStatus('Location cleared', 'info');
                setTimeout(() => {
                    locationStatus.style.display = 'none';
                }, 2000);
            }
            
            function showLocationStatus(message, type) {
                locationStatus.style.display = 'block';
                locationStatus.className = `mt-2`;
                locationStatus.innerHTML = `<small class="text-${type === 'error' ? 'danger' : type === 'success' ? 'success' : 'info'}">${message}</small>`;
            }
            
            // Analyze image
            analyzeBtn.addEventListener('click', async () => {
                const file = fileInput.files[0];
                const latitude = document.getElementById('latitude').value;
                const longitude = document.getElementById('longitude').value;
                
                if (!file) {
                    alert('Please select an image file');
                    return;
                }
                
                console.log('Starting analysis for file:', file.name);
                analyzeBtn.disabled = true;
                analyzeBtn.textContent = 'Analyzing...';
                
                const formData = new FormData();
                formData.append('file', file);
                if (latitude) formData.append('latitude', latitude);
                if (longitude) formData.append('longitude', longitude);
                
                try {
                    console.log('Sending request to /analyze');
                    const response = await fetch('/analyze', {
                        method: 'POST',
                        body: formData
                    });
                    
                    console.log('Response status:', response.status);
                    
                    if (!response.ok) {
                        const errorText = await response.text();
                        throw new Error(`Server error: ${response.status} - ${errorText}`);
                    }
                    
                    const result = await response.json();
                    console.log('Analysis result:', result);
                    displayResults(result);
                    loadReports(); // Refresh reports
                } catch (error) {
                    console.error('Error:', error);
                    alert('Error analyzing image: ' + error.message);
                } finally {
                    analyzeBtn.disabled = false;
                    analyzeBtn.textContent = 'Analyze Image';
                }
            });
            
            function displayResults(result) {
                const diseaseResult = document.getElementById('diseaseResult');
                const weatherResult = document.getElementById('weatherResult');
                
                // Disease analysis
                diseaseResult.innerHTML = `
                    <p><strong>Disease:</strong> ${result.prediction.predicted_disease}</p>
                    <p><strong>Confidence:</strong> ${(result.prediction.confidence_score * 100).toFixed(1)}%</p>
                    <p><strong>Severity:</strong> ${result.prediction.severity}</p>
                    <p><strong>Healthy:</strong> ${result.prediction.is_healthy ? 'Yes' : 'No'}</p>
                `;
                
                // Weather and risk (with null checks)
                let weatherHtml = '';
                if (result.weather && result.weather.temperature !== undefined) {
                    weatherHtml = `
                        <p><strong>Temperature:</strong> ${result.weather.temperature}°C</p>
                        <p><strong>Humidity:</strong> ${result.weather.humidity}%</p>
                    `;
                } else {
                    weatherHtml = `<p class="text-muted"><em>No weather data available</em></p>`;
                }
                
                if (result.risk && result.risk.risk_level !== undefined) {
                    const riskClass = result.risk.risk_level === 'high' ? 'danger' : 
                                    result.risk.risk_level === 'medium' ? 'warning' : 'success';
                    weatherHtml += `
                        <p><strong>Risk Level:</strong> <span class="badge bg-${riskClass}">${result.risk.risk_level}</span></p>
                        <p><strong>Risk Score:</strong> ${result.risk.risk_score}/100</p>
                    `;
                } else {
                    weatherHtml += `<p class="text-muted"><em>No risk assessment available</em></p>`;
                }
                
                weatherResult.innerHTML = weatherHtml;
                
                results.style.display = 'block';
                results.scrollIntoView({ behavior: 'smooth' });
            }
            
            // Load and display reports
            async function loadReports() {
                try {
                    const response = await fetch('/reports');
                    const reports = await response.json();
                    
                    displayReports(reports);
                    updateMap(reports);
                } catch (error) {
                    console.error('Error loading reports:', error);
                }
            }
            
            function displayReports(reports) {
                const reportsList = document.getElementById('reportsList');
                reportsList.innerHTML = '';
                
                reports.forEach(report => {
                    const col = document.createElement('div');
                    col.className = 'col-md-4 mb-3';
                    col.innerHTML = `
                        <div class="card">
                            <div class="card-body">
                                <h6 class="card-title">${report.predicted_disease}</h6>
                                <p class="card-text">
                                    <small class="text-muted">
                                        Confidence: ${(report.confidence_score * 100).toFixed(1)}%<br>
                                        ${report.location_name || 'Unknown location'}<br>
                                        ${new Date(report.timestamp).toLocaleDateString()}
                                    </small>
                                </p>
                            </div>
                        </div>
                    `;
                    reportsList.appendChild(col);
                });
            }
            
            function updateMap(reports) {
                // Clear existing markers
                markers.forEach(marker => map.removeLayer(marker));
                markers = [];
                
                // Add new markers
                reports.forEach(report => {
                    if (report.latitude && report.longitude) {
                        const color = report.verified ? 'green' : 'red';
                        const marker = L.circleMarker([report.latitude, report.longitude], {
                            color: color,
                            fillColor: color,
                            fillOpacity: 0.7,
                            radius: 8
                        }).addTo(map);
                        
                        marker.bindPopup(`
                            <strong>${report.predicted_disease}</strong><br>
                            Confidence: ${(report.confidence_score * 100).toFixed(1)}%<br>
                            Location: ${report.location_name || 'Unknown'}<br>
                            Date: ${new Date(report.timestamp).toLocaleDateString()}
                        `);
                        
                        markers.push(marker);
                    }
                });
            }
            
            // Initialize on page load
            document.addEventListener('DOMContentLoaded', () => {
                initMap();
            });
        </script>
    </body>
    </html>
    """

@app.post("/analyze")
async def analyze_image(
    file: UploadFile = File(...),
    latitude: Optional[float] = Form(None),
    longitude: Optional[float] = Form(None),
    db: Session = Depends(get_db)
):
    """Analyze uploaded plant image for disease detection"""
    
    # Validate file type
    if not file.content_type.startswith('image/'):
        raise HTTPException(status_code=400, detail="File must be an image")
    
    # Save uploaded file
    file_path = os.path.join(settings.upload_dir, f"{datetime.now().timestamp()}_{file.filename}")
    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
    
    try:
        # Predict disease
        prediction = disease_predictor.predict(file_path)
        
        # Get weather data if coordinates provided
        weather_data = None
        risk_assessment = None
        
        if latitude and longitude:
            try:
                weather_data = weather_service.get_current_weather(latitude, longitude)
                if weather_data and weather_data.get('temperature') is not None:
                    risk_assessment = risk_calculator.calculate_disease_risk(weather_data, prediction['predicted_disease'])
                    
                    # Save weather data to database
                    weather_record = WeatherData(
                        latitude=latitude,
                        longitude=longitude,
                        temperature=weather_data['temperature'],
                        humidity=weather_data['humidity'],
                        precipitation=weather_data['precipitation'],
                        wind_speed=weather_data['wind_speed']
                    )
                    db.add(weather_record)
                else:
                    weather_data = None
                    risk_assessment = None
            except Exception as e:
                print(f"Weather service error: {e}")
                weather_data = None
                risk_assessment = None
        
        # Save disease report to database
        report = DiseaseReport(
            image_path=file_path,
            predicted_disease=prediction['predicted_disease'],
            confidence_score=prediction['confidence_score'],
            latitude=latitude,
            longitude=longitude,
            location_name=weather_data['location']['city'] if weather_data else None
        )
        db.add(report)
        db.commit()
        
        return {
            "prediction": prediction,
            "weather": weather_data,
            "risk": risk_assessment,
            "report_id": report.id
        }
        
    except Exception as e:
        # Clean up uploaded file on error
        if os.path.exists(file_path):
            os.remove(file_path)
        raise HTTPException(status_code=500, detail=f"Error analyzing image: {str(e)}")

@app.get("/reports")
async def get_reports(db: Session = Depends(get_db)):
    """Get all disease reports"""
    reports = db.query(DiseaseReport).order_by(DiseaseReport.timestamp.desc()).limit(50).all()
    return [
        {
            "id": report.id,
            "predicted_disease": report.predicted_disease,
            "confidence_score": report.confidence_score,
            "latitude": report.latitude,
            "longitude": report.longitude,
            "location_name": report.location_name,
            "timestamp": report.timestamp.isoformat(),
            "verified": report.verified
        }
        for report in reports
    ]

@app.get("/forecast/{latitude}/{longitude}")
async def get_disease_forecast(latitude: float, longitude: float, db: Session = Depends(get_db)):
    """Get disease risk forecast for given coordinates"""
    
    # Get weather forecast
    weather_forecast = weather_service.get_weather_forecast(latitude, longitude, 7)
    
    # Calculate risk for each day
    forecasts = []
    for weather in weather_forecast:
        risk = risk_calculator.calculate_disease_risk(weather, 'general')
        forecasts.append({
            "date": weather['datetime'].isoformat(),
            "weather": weather,
            "risk": risk
        })
    
    return {"forecasts": forecasts}

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "timestamp": datetime.utcnow().isoformat()}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host=settings.host, port=settings.port, reload=settings.debug)
