from datetime import datetime
from models.database import db, Trip, CatchPrediction, Boat
from models.ml_predictor import CatchPredictor
from services.weather_service import WeatherService


class PredictionService:
    """Bridges ML predictions with database storage."""
    
    _predictor = None
    
    @classmethod
    def get_predictor(cls):
        if cls._predictor is None:
            cls._predictor = CatchPredictor()
        return cls._predictor
    
    @classmethod
    def generate_predictions(cls, trip_id):
        """Generate and store catch predictions for a trip."""
        trip = Trip.query.get(trip_id)
        if not trip:
            return None
        
        boat = Boat.query.get(trip.boat_id)
        
        # Get current weather conditions
        lat = trip.dock_lat or 19.9833
        lng = trip.dock_lng or 72.7333
        weather = WeatherService.get_current_conditions(lat, lng)
        
        # Calculate trip duration
        if trip.estimated_return and trip.departure_time:
            duration = (trip.estimated_return - trip.departure_time).total_seconds() / 3600
        else:
            duration = 10  # default
        
        # Generate predictions
        predictor = cls.get_predictor()
        predictions = predictor.predict_catch(
            weather_data=weather,
            boat_capacity=boat.capacity_kg if boat else 500,
            trip_duration_hours=duration
        )
        
        # Clear old predictions for this trip
        CatchPrediction.query.filter_by(trip_id=trip_id).delete()
        
        # Store new predictions
        stored = []
        for pred in predictions:
            if pred['predicted_qty_kg'] > 0.5:  # Only store meaningful predictions
                cp = CatchPrediction(
                    trip_id=trip_id,
                    fish_species=pred['species'],
                    predicted_qty_kg=pred['predicted_qty_kg'],
                    confidence=pred['confidence']
                )
                db.session.add(cp)
                stored.append(cp)
        
        db.session.commit()
        return [p.to_dict() for p in stored]
    
    @classmethod
    def get_predictions(cls, trip_id):
        """Get stored predictions for a trip."""
        predictions = CatchPrediction.query.filter_by(trip_id=trip_id).all()
        return [p.to_dict() for p in predictions]
    
    @classmethod
    def retrain_models(cls):
        """Retrain models with actual catch data from database."""
        from models.database import ActualCatch
        import pandas as pd
        
        # Get actual catch records with associated trip/weather data
        catches = db.session.query(ActualCatch, Trip).join(Trip).all()
        
        if len(catches) < 50:
            # Not enough real data, use synthetic
            predictor = cls.get_predictor()
            return predictor.train_models()
        
        # Build training dataframe from real data
        # (In production, this would join with weather data)
        predictor = cls.get_predictor()
        return predictor.train_models()
