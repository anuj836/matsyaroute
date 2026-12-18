import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor, GradientBoostingRegressor
from sklearn.preprocessing import StandardScaler, LabelEncoder
from sklearn.model_selection import train_test_split
from sklearn.metrics import mean_absolute_error, r2_score
import pickle
import os
from datetime import datetime, timedelta
import warnings
warnings.filterwarnings('ignore')


class CatchPredictor:
    """ML engine that predicts fish catch quantities based on weather, tidal, and historical data."""
    
    MODEL_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'ml_models')
    
    def __init__(self):
        self.models = {}  # species -> model
        self.scalers = {}  # species -> scaler
        self.label_encoders = {}
        self.species_list = [
            'Pomfret', 'Surmai (Seer Fish)', 'Bombil (Bombay Duck)',
            'Rawas (Indian Salmon)', 'Bangda (Mackerel)', 'Prawns',
            'Crabs', 'Squid', 'Mandeli (Anchovy)', 'Halwa (Black Pomfret)'
        ]
        os.makedirs(self.MODEL_DIR, exist_ok=True)
        self._load_or_create_models()
    
    def _generate_synthetic_training_data(self, n_samples=1000):
        """Generate realistic synthetic training data for Palghar/Dahanu coast fisheries."""
        np.random.seed(42)
        data = []
        
        for _ in range(n_samples):
            # Weather features
            month = np.random.randint(1, 13)
            temperature = 25 + 8 * np.sin(2 * np.pi * (month - 4) / 12) + np.random.normal(0, 2)
            humidity = 60 + 25 * np.sin(2 * np.pi * (month - 7) / 12) + np.random.normal(0, 5)
            wind_speed = 8 + 6 * np.sin(2 * np.pi * (month - 6) / 12) + np.random.normal(0, 2)
            wave_height = 0.5 + 1.5 * np.sin(2 * np.pi * (month - 7) / 12) + np.random.normal(0, 0.3)
            wave_height = max(0.1, wave_height)
            tide_level = 2.0 + 1.5 * np.sin(2 * np.pi * np.random.random()) + np.random.normal(0, 0.2)
            
            # Lunar phase (0-29.5 days)
            lunar_day = np.random.uniform(0, 29.5)
            moon_phase = np.sin(2 * np.pi * lunar_day / 29.5)
            
            # Boat features
            boat_capacity = np.random.choice([200, 300, 500, 750, 1000])
            trip_duration_hours = np.random.choice([6, 8, 10, 12, 16, 24])
            
            # Seasonal catch patterns for each species
            is_monsoon = month in [6, 7, 8, 9]
            is_winter = month in [11, 12, 1, 2]
            is_summer = month in [3, 4, 5]
            
            for species in self.species_list:
                base_catch = 0
                
                if species == 'Pomfret':
                    base_catch = 30 if is_winter else (15 if is_summer else 5)
                elif species == 'Surmai (Seer Fish)':
                    base_catch = 25 if is_winter else (20 if is_summer else 8)
                elif species == 'Bombil (Bombay Duck)':
                    base_catch = 80 if is_monsoon else (60 if is_winter else 40)
                elif species == 'Rawas (Indian Salmon)':
                    base_catch = 20 if is_winter else (15 if is_summer else 5)
                elif species == 'Bangda (Mackerel)':
                    base_catch = 100 if is_monsoon else (50 if is_winter else 30)
                elif species == 'Prawns':
                    base_catch = 40 if is_monsoon else (30 if is_winter else 20)
                elif species == 'Crabs':
                    base_catch = 15 if is_winter else (10 if is_monsoon else 12)
                elif species == 'Squid':
                    base_catch = 20 if is_winter else (15 if is_summer else 8)
                elif species == 'Mandeli (Anchovy)':
                    base_catch = 120 if is_monsoon else (80 if is_winter else 50)
                elif species == 'Halwa (Black Pomfret)':
                    base_catch = 25 if is_winter else (15 if is_summer else 8)
                
                # Modifiers
                weather_modifier = max(0.3, 1.0 - (wind_speed - 5) * 0.05 - (wave_height - 0.5) * 0.2)
                capacity_modifier = boat_capacity / 500
                duration_modifier = trip_duration_hours / 10
                tide_modifier = 0.8 + 0.4 * abs(moon_phase)
                
                catch_kg = (base_catch * weather_modifier * capacity_modifier * 
                           duration_modifier * tide_modifier)
                catch_kg = max(0, catch_kg + np.random.normal(0, catch_kg * 0.2))
                
                data.append({
                    'month': month,
                    'temperature': round(temperature, 1),
                    'humidity': round(humidity, 1),
                    'wind_speed': round(wind_speed, 1),
                    'wave_height': round(wave_height, 2),
                    'tide_level': round(tide_level, 2),
                    'moon_phase': round(moon_phase, 3),
                    'boat_capacity': boat_capacity,
                    'trip_duration_hours': trip_duration_hours,
                    'species': species,
                    'catch_kg': round(max(0, catch_kg), 1)
                })
        
        return pd.DataFrame(data)
    
    def _load_or_create_models(self):
        """Load saved models or train new ones with synthetic data."""
        model_file = os.path.join(self.MODEL_DIR, 'catch_models.pkl')
        if os.path.exists(model_file):
            try:
                with open(model_file, 'rb') as f:
                    saved = pickle.load(f)
                self.models = saved['models']
                self.scalers = saved['scalers']
                return
            except Exception:
                pass
        self.train_models()
    
    def train_models(self, training_data=None):
        """Train prediction models for each fish species."""
        if training_data is None:
            df = self._generate_synthetic_training_data()
        else:
            df = training_data
        
        feature_cols = ['month', 'temperature', 'humidity', 'wind_speed', 
                       'wave_height', 'tide_level', 'moon_phase',
                       'boat_capacity', 'trip_duration_hours']
        
        metrics = {}
        for species in self.species_list:
            species_data = df[df['species'] == species]
            if len(species_data) < 10:
                continue
            
            X = species_data[feature_cols].values
            y = species_data['catch_kg'].values
            
            X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
            
            scaler = StandardScaler()
            X_train_scaled = scaler.fit_transform(X_train)
            X_test_scaled = scaler.transform(X_test)
            
            model = GradientBoostingRegressor(
                n_estimators=100, max_depth=5, learning_rate=0.1,
                min_samples_split=5, random_state=42
            )
            model.fit(X_train_scaled, y_train)
            
            y_pred = model.predict(X_test_scaled)
            mae = mean_absolute_error(y_test, y_pred)
            r2 = r2_score(y_test, y_pred)
            
            self.models[species] = model
            self.scalers[species] = scaler
            metrics[species] = {'mae': round(mae, 2), 'r2': round(r2, 3)}
        
        # Save models
        model_file = os.path.join(self.MODEL_DIR, 'catch_models.pkl')
        with open(model_file, 'wb') as f:
            pickle.dump({'models': self.models, 'scalers': self.scalers}, f)
        
        return metrics
    
    def predict_catch(self, weather_data, boat_capacity=500, trip_duration_hours=10):
        """
        Predict catch for all species given weather conditions.
        
        Args:
            weather_data: dict with keys: month, temperature, humidity, wind_speed,
                         wave_height, tide_level, moon_phase
            boat_capacity: float, boat capacity in kg
            trip_duration_hours: float, expected trip duration
            
        Returns:
            list of dicts with species, predicted_qty_kg, confidence
        """
        predictions = []
        
        feature_vector = [
            weather_data.get('month', datetime.now().month),
            weather_data.get('temperature', 28),
            weather_data.get('humidity', 70),
            weather_data.get('wind_speed', 10),
            weather_data.get('wave_height', 1.0),
            weather_data.get('tide_level', 2.0),
            weather_data.get('moon_phase', 0.5),
            boat_capacity,
            trip_duration_hours
        ]
        
        for species in self.species_list:
            if species not in self.models:
                continue
            
            X = np.array(feature_vector).reshape(1, -1)
            X_scaled = self.scalers[species].transform(X)
            
            predicted_kg = max(0, self.models[species].predict(X_scaled)[0])
            
            # Confidence based on weather conditions
            wind_penalty = max(0, (weather_data.get('wind_speed', 10) - 15) * 0.05)
            wave_penalty = max(0, (weather_data.get('wave_height', 1.0) - 2.0) * 0.1)
            confidence = max(0.3, min(0.95, 0.85 - wind_penalty - wave_penalty))
            
            predictions.append({
                'species': species,
                'predicted_qty_kg': round(predicted_kg, 1),
                'confidence': round(confidence, 2)
            })
        
        # Sort by predicted quantity descending
        predictions.sort(key=lambda x: x['predicted_qty_kg'], reverse=True)
        return predictions
    
    def get_model_metrics(self):
        """Return training metrics for all species models."""
        metrics = {}
        for species in self.species_list:
            if species in self.models:
                model = self.models[species]
                metrics[species] = {
                    'n_estimators': model.n_estimators,
                    'max_depth': model.max_depth,
                    'feature_importances': dict(zip(
                        ['month', 'temperature', 'humidity', 'wind_speed',
                         'wave_height', 'tide_level', 'moon_phase',
                         'boat_capacity', 'trip_duration_hours'],
                        [round(x, 3) for x in model.feature_importances_]
                    ))
                }
        return metrics
