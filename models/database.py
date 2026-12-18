"""
MatsyaRoute Database Models

SQLAlchemy models for the MatsyaRoute fishing supply chain platform.
Covers users, boats, trips, catch predictions, bidding, cold-chain
logistics, weather data, and dock management.
"""

from datetime import datetime, timezone
from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash

db = SQLAlchemy()


class User(db.Model, UserMixin):
    """User accounts for fishermen, distributors, and logistics operators."""

    __tablename__ = 'user'

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    role = db.Column(db.String(20), nullable=False)  # fisherman, distributor, logistics
    full_name = db.Column(db.String(120))
    phone = db.Column(db.String(20))
    location = db.Column(db.String(120))
    lat = db.Column(db.Float)
    lng = db.Column(db.Float)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    def set_password(self, password):
        """Hash and store the user's password."""
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        """Verify a plaintext password against the stored hash."""
        return check_password_hash(self.password_hash, password)

    def to_dict(self):
        return {
            'id': self.id,
            'username': self.username,
            'email': self.email,
            'role': self.role,
            'full_name': self.full_name,
            'phone': self.phone,
            'location': self.location,
            'lat': self.lat,
            'lng': self.lng,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }

    def __repr__(self):
        return f'<User {self.username} ({self.role})>'


class Boat(db.Model):
    """Fishing boats registered on the platform."""

    __tablename__ = 'boat'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    owner_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    registration_number = db.Column(db.String(50), unique=True)
    capacity_kg = db.Column(db.Float, default=500)
    home_dock = db.Column(db.String(100))
    gps_lat = db.Column(db.Float)
    gps_lng = db.Column(db.Float)
    status = db.Column(db.String(20), default='docked')  # at_sea, docked, maintenance
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    # Relationships
    owner = db.relationship('User', backref='boats')
    trips = db.relationship('Trip', backref='boat', lazy='dynamic')

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'owner_id': self.owner_id,
            'registration_number': self.registration_number,
            'capacity_kg': self.capacity_kg,
            'home_dock': self.home_dock,
            'gps_lat': self.gps_lat,
            'gps_lng': self.gps_lng,
            'status': self.status,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }

    def __repr__(self):
        return f'<Boat {self.name} ({self.status})>'


class Trip(db.Model):
    """Fishing trips associated with a boat."""

    __tablename__ = 'trip'

    id = db.Column(db.Integer, primary_key=True)
    boat_id = db.Column(db.Integer, db.ForeignKey('boat.id'), nullable=False)
    departure_time = db.Column(db.DateTime, nullable=False)
    estimated_return = db.Column(db.DateTime)
    actual_return = db.Column(db.DateTime)
    dock_name = db.Column(db.String(100))
    dock_lat = db.Column(db.Float)
    dock_lng = db.Column(db.Float)
    status = db.Column(db.String(20), default='active')  # active, returning, completed, cancelled
    notes = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    # Relationships
    predictions = db.relationship('CatchPrediction', backref='trip', lazy='dynamic')
    actual_catches = db.relationship('ActualCatch', backref='trip', lazy='dynamic')
    bids = db.relationship('Bid', backref='trip', lazy='dynamic')

    def to_dict(self):
        return {
            'id': self.id,
            'boat_id': self.boat_id,
            'departure_time': self.departure_time.isoformat() if self.departure_time else None,
            'estimated_return': self.estimated_return.isoformat() if self.estimated_return else None,
            'actual_return': self.actual_return.isoformat() if self.actual_return else None,
            'dock_name': self.dock_name,
            'dock_lat': self.dock_lat,
            'dock_lng': self.dock_lng,
            'status': self.status,
            'notes': self.notes,
            'predictions_count': self.predictions.count(),
            'bids_count': self.bids.count(),
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }

    def __repr__(self):
        return f'<Trip {self.id} ({self.status})>'


class CatchPrediction(db.Model):
    """ML-generated predictions for expected catch on a trip."""

    __tablename__ = 'catch_prediction'

    id = db.Column(db.Integer, primary_key=True)
    trip_id = db.Column(db.Integer, db.ForeignKey('trip.id'), nullable=False)
    fish_species = db.Column(db.String(50), nullable=False)
    predicted_qty_kg = db.Column(db.Float, nullable=False)
    confidence = db.Column(db.Float, default=0.7)
    model_version = db.Column(db.String(20), default='v1')
    predicted_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    def to_dict(self):
        return {
            'id': self.id,
            'trip_id': self.trip_id,
            'fish_species': self.fish_species,
            'predicted_qty_kg': self.predicted_qty_kg,
            'confidence': self.confidence,
            'model_version': self.model_version,
            'predicted_at': self.predicted_at.isoformat() if self.predicted_at else None,
        }

    def __repr__(self):
        return f'<CatchPrediction {self.fish_species}: {self.predicted_qty_kg}kg>'


class ActualCatch(db.Model):
    """Recorded actual catch data after a trip returns."""

    __tablename__ = 'actual_catch'

    id = db.Column(db.Integer, primary_key=True)
    trip_id = db.Column(db.Integer, db.ForeignKey('trip.id'), nullable=False)
    fish_species = db.Column(db.String(50), nullable=False)
    quantity_kg = db.Column(db.Float, nullable=False)
    quality_grade = db.Column(db.String(1), default='A')  # A, B, C
    recorded_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    def to_dict(self):
        return {
            'id': self.id,
            'trip_id': self.trip_id,
            'fish_species': self.fish_species,
            'quantity_kg': self.quantity_kg,
            'quality_grade': self.quality_grade,
            'recorded_at': self.recorded_at.isoformat() if self.recorded_at else None,
        }

    def __repr__(self):
        return f'<ActualCatch {self.fish_species}: {self.quantity_kg}kg (Grade {self.quality_grade})>'


class Bid(db.Model):
    """Pre-arrival bids placed by distributors on predicted catches."""

    __tablename__ = 'bid'

    id = db.Column(db.Integer, primary_key=True)
    trip_id = db.Column(db.Integer, db.ForeignKey('trip.id'), nullable=False)
    bidder_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    fish_species = db.Column(db.String(50), nullable=False)
    quantity_kg = db.Column(db.Float, nullable=False)
    price_per_kg = db.Column(db.Float, nullable=False)
    total_amount = db.Column(db.Float, nullable=False)
    status = db.Column(db.String(20), default='pending')  # pending, accepted, rejected, expired
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    expires_at = db.Column(db.DateTime)

    # Relationships
    bidder = db.relationship('User', backref='bids')

    def to_dict(self):
        return {
            'id': self.id,
            'trip_id': self.trip_id,
            'bidder_id': self.bidder_id,
            'bidder_name': self.bidder.full_name or self.bidder.username if self.bidder else None,
            'fish_species': self.fish_species,
            'quantity_kg': self.quantity_kg,
            'price_per_kg': self.price_per_kg,
            'total_amount': self.total_amount,
            'status': self.status,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'expires_at': self.expires_at.isoformat() if self.expires_at else None,
        }

    def __repr__(self):
        return f'<Bid {self.id} {self.fish_species} ₹{self.price_per_kg}/kg ({self.status})>'


class ColdChainTruck(db.Model):
    """Cold-chain refrigerated trucks for fish transport."""

    __tablename__ = 'cold_chain_truck'

    id = db.Column(db.Integer, primary_key=True)
    vehicle_number = db.Column(db.String(20), unique=True, nullable=False)
    driver_name = db.Column(db.String(100), nullable=False)
    driver_phone = db.Column(db.String(20))
    capacity_kg = db.Column(db.Float, default=2000)
    current_lat = db.Column(db.Float)
    current_lng = db.Column(db.Float)
    temperature = db.Column(db.Float, default=-18.0)
    status = db.Column(db.String(20), default='available')  # available, en_route, loading, delivering, offline
    operator_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    # Relationships
    operator = db.relationship('User', backref='trucks')

    def to_dict(self):
        return {
            'id': self.id,
            'vehicle_number': self.vehicle_number,
            'driver_name': self.driver_name,
            'driver_phone': self.driver_phone,
            'capacity_kg': self.capacity_kg,
            'current_lat': self.current_lat,
            'current_lng': self.current_lng,
            'temperature': self.temperature,
            'status': self.status,
            'operator_id': self.operator_id,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }

    def __repr__(self):
        return f'<ColdChainTruck {self.vehicle_number} ({self.status})>'


class DispatchOrder(db.Model):
    """Dispatch orders linking accepted bids to cold-chain trucks."""

    __tablename__ = 'dispatch_order'

    id = db.Column(db.Integer, primary_key=True)
    bid_id = db.Column(db.Integer, db.ForeignKey('bid.id'), nullable=False)
    truck_id = db.Column(db.Integer, db.ForeignKey('cold_chain_truck.id'), nullable=False)
    pickup_dock = db.Column(db.String(100), nullable=False)
    pickup_time = db.Column(db.DateTime)
    delivery_address = db.Column(db.String(200))
    estimated_delivery = db.Column(db.DateTime)
    actual_delivery = db.Column(db.DateTime)
    status = db.Column(db.String(20), default='scheduled')  # scheduled, en_route, loading, delivered, cancelled
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    # Relationships
    bid = db.relationship('Bid', backref='dispatch_order')
    truck = db.relationship('ColdChainTruck', backref='dispatch_orders')

    def to_dict(self):
        return {
            'id': self.id,
            'bid_id': self.bid_id,
            'truck_id': self.truck_id,
            'pickup_dock': self.pickup_dock,
            'pickup_time': self.pickup_time.isoformat() if self.pickup_time else None,
            'delivery_address': self.delivery_address,
            'estimated_delivery': self.estimated_delivery.isoformat() if self.estimated_delivery else None,
            'actual_delivery': self.actual_delivery.isoformat() if self.actual_delivery else None,
            'status': self.status,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }

    def __repr__(self):
        return f'<DispatchOrder {self.id} ({self.status})>'


class WeatherData(db.Model):
    """Cached weather and marine condition data for fishing locations."""

    __tablename__ = 'weather_data'

    id = db.Column(db.Integer, primary_key=True)
    location = db.Column(db.String(100), nullable=False)
    date = db.Column(db.Date, nullable=False)
    temperature = db.Column(db.Float)
    humidity = db.Column(db.Float)
    wind_speed = db.Column(db.Float)
    wind_direction = db.Column(db.Float)
    wave_height = db.Column(db.Float)
    tide_level = db.Column(db.Float)
    conditions = db.Column(db.String(50))
    fetched_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    def to_dict(self):
        return {
            'id': self.id,
            'location': self.location,
            'date': self.date.isoformat() if self.date else None,
            'temperature': self.temperature,
            'humidity': self.humidity,
            'wind_speed': self.wind_speed,
            'wind_direction': self.wind_direction,
            'wave_height': self.wave_height,
            'tide_level': self.tide_level,
            'conditions': self.conditions,
            'fetched_at': self.fetched_at.isoformat() if self.fetched_at else None,
        }

    def __repr__(self):
        return f'<WeatherData {self.location} {self.date}>'


class Dock(db.Model):
    """Fishing docks and landing points along the coast."""

    __tablename__ = 'dock'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), unique=True, nullable=False)
    location = db.Column(db.String(100))
    lat = db.Column(db.Float, nullable=False)
    lng = db.Column(db.Float, nullable=False)
    capacity = db.Column(db.Integer, default=50)
    active = db.Column(db.Boolean, default=True)

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'location': self.location,
            'lat': self.lat,
            'lng': self.lng,
            'capacity': self.capacity,
            'active': self.active,
        }

    def __repr__(self):
        return f'<Dock {self.name}>'
