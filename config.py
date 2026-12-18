import os


class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'matsyaroute-secret-key-dev-2024'
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL') or 'sqlite:///matsyaroute.db'
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # Weather API (OpenMeteo - free, no key needed)
    WEATHER_API_BASE = 'https://api.open-meteo.com/v1'

    # Marine API (free tidal data)
    MARINE_API_BASE = 'https://marine-api.open-meteo.com/v1/marine'

    # Default coordinates for Dahanu/Palghar coast
    DEFAULT_LAT = 19.9833
    DEFAULT_LNG = 72.7333

    # Prediction settings
    PREDICTION_UPDATE_INTERVAL = 3600  # seconds
    BID_EXPIRY_HOURS = 4

    # Fish species common in Palghar/Dahanu coast
    FISH_SPECIES = [
        'Pomfret', 'Surmai (Seer Fish)', 'Bombil (Bombay Duck)',
        'Rawas (Indian Salmon)', 'Bangda (Mackerel)', 'Prawns',
        'Crabs', 'Squid', 'Mandeli (Anchovy)', 'Halwa (Black Pomfret)'
    ]

    # Docks in Palghar district
    DOCKS = [
        {'name': 'Dahanu Jetty', 'lat': 19.9833, 'lng': 72.7333, 'location': 'Dahanu'},
        {'name': 'Uttan Landing', 'lat': 19.2833, 'lng': 72.7833, 'location': 'Uttan'},
        {'name': 'Arnala Jetty', 'lat': 19.4617, 'lng': 72.7283, 'location': 'Arnala'},
        {'name': 'Satpati Port', 'lat': 19.7167, 'lng': 72.7000, 'location': 'Satpati'},
        {'name': 'Kelwa Jetty', 'lat': 19.5833, 'lng': 72.7167, 'location': 'Kelwa'},
        {'name': 'Vasai Jetty', 'lat': 19.3667, 'lng': 72.8000, 'location': 'Vasai'},
    ]
