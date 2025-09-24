#!/usr/bin/env python3
"""
AI Crop Disease Tracker - Main Application Runner
"""

import uvicorn
from config import settings

if __name__ == "__main__":
    print("🌱 Starting AI Crop Disease Tracker...")
    print(f"📍 Server running on http://{settings.host}:{settings.port}")
    print(f"🔧 Debug mode: {settings.debug}")
    
    uvicorn.run(
        "main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.debug,
        log_level="info"
    )
