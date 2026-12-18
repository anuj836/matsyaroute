"""JSON API routes for MatsyaRoute."""
from flask import Blueprint, jsonify, request
from flask_login import login_required
from datetime import datetime
from models.database import db, Boat, Trip, Bid, ColdChainTruck, CatchPrediction
from services.weather_service import WeatherService
from services.prediction_service import PredictionService
from services.bidding_service import BiddingService

api_bp = Blueprint('api', __name__)


@api_bp.route('/health')
def health():
    return jsonify({'status': 'healthy', 'timestamp': datetime.utcnow().isoformat(),
                    'app': 'MatsyaRoute'})


@api_bp.route('/predictions/<int:trip_id>')
@login_required
def get_predictions(trip_id):
    preds = PredictionService.get_predictions(trip_id)
    return jsonify({'trip_id': trip_id, 'predictions': preds})


@api_bp.route('/predictions/<int:trip_id>/refresh', methods=['POST'])
@login_required
def refresh_predictions(trip_id):
    preds = PredictionService.generate_predictions(trip_id)
    if preds is None:
        return jsonify({'error': 'Trip not found'}), 404
    return jsonify({'trip_id': trip_id, 'predictions': preds, 'refreshed': True})


@api_bp.route('/weather')
def get_weather():
    lat = request.args.get('lat', 19.9833, type=float)
    lng = request.args.get('lng', 72.7333, type=float)
    weather = WeatherService.get_current_conditions(lat, lng)
    return jsonify(weather)


@api_bp.route('/boats/status')
@login_required
def boats_status():
    boats = Boat.query.all()
    return jsonify({'boats': [b.to_dict() for b in boats]})


@api_bp.route('/bids/live/<int:trip_id>')
@login_required
def live_bids(trip_id):
    bids = BiddingService.get_active_bids_for_trip(trip_id)
    return jsonify({'trip_id': trip_id, 'bids': bids})


@api_bp.route('/trucks/available')
@login_required
def available_trucks():
    trucks = ColdChainTruck.query.filter_by(status='available').all()
    return jsonify({'trucks': [t.to_dict() for t in trucks]})


@api_bp.route('/market-prices')
def market_prices():
    prices = BiddingService.get_market_prices()
    return jsonify(prices)
