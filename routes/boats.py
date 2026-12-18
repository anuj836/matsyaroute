"""Boat management routes for MatsyaRoute."""
from flask import Blueprint, render_template, redirect, url_for, flash, request, current_app
from flask_login import login_required, current_user
from datetime import datetime, timedelta
from models.database import db, Boat, Trip, CatchPrediction, ActualCatch, Bid, Dock
from services.prediction_service import PredictionService

boats_bp = Blueprint('boats', __name__)


@boats_bp.route('/')
@login_required
def list():
    if current_user.role == 'fisherman':
        boats = Boat.query.filter_by(owner_id=current_user.id).all()
    else:
        boats = Boat.query.all()
    return render_template('boats/list.html', boats=boats)


@boats_bp.route('/<int:boat_id>')
@login_required
def detail(boat_id):
    boat = Boat.query.get_or_404(boat_id)
    active_trip = Trip.query.filter(
        Trip.boat_id == boat_id,
        Trip.status.in_(['active', 'returning'])
    ).first()

    predictions = []
    bids = []
    if active_trip:
        predictions = CatchPrediction.query.filter_by(trip_id=active_trip.id).all()
        bids = Bid.query.filter_by(trip_id=active_trip.id).order_by(Bid.price_per_kg.desc()).all()

    trip_history = Trip.query.filter_by(boat_id=boat_id, status='completed')\
        .order_by(Trip.actual_return.desc()).limit(10).all()

    docks = current_app.config.get('DOCKS', [])
    species = current_app.config.get('FISH_SPECIES', [])

    return render_template('boats/detail.html', boat=boat,
                           active_trip=active_trip, predictions=predictions,
                           bids=bids, trip_history=trip_history,
                           docks=docks, species=species)


@boats_bp.route('/add', methods=['GET', 'POST'])
@login_required
def add():
    if current_user.role != 'fisherman':
        flash('Only fishermen can add boats.', 'warning')
        return redirect(url_for('boats.list'))

    docks = current_app.config.get('DOCKS', [])

    if request.method == 'POST':
        def safe_float(val, default=None):
            try:
                return float(val) if val else default
            except (ValueError, TypeError):
                return default

        boat = Boat(
            name=request.form.get('name', '').strip(),
            owner_id=current_user.id,
            registration_number=request.form.get('registration_number', '').strip(),
            capacity_kg=safe_float(request.form.get('capacity_kg'), 500),
            home_dock=request.form.get('home_dock', ''),
            gps_lat=safe_float(request.form.get('gps_lat')),
            gps_lng=safe_float(request.form.get('gps_lng')),
            status='docked'
        )
        db.session.add(boat)
        db.session.commit()
        flash(f'Boat "{boat.name}" added successfully!', 'success')
        return redirect(url_for('boats.detail', boat_id=boat.id))

    return render_template('boats/add.html', docks=docks)


@boats_bp.route('/<int:boat_id>/start-trip', methods=['POST'])
@login_required
def start_trip(boat_id):
    boat = Boat.query.get_or_404(boat_id)
    if boat.owner_id != current_user.id:
        flash('Only the boat owner can start trips.', 'danger')
        return redirect(url_for('boats.detail', boat_id=boat_id))

    if boat.status != 'docked':
        flash('Boat must be docked to start a trip.', 'warning')
        return redirect(url_for('boats.detail', boat_id=boat_id))

    dock_name = request.form.get('dock_name', boat.home_dock)
    hours = float(request.form.get('estimated_return_hours', 10))

    # Find dock coordinates
    docks = current_app.config.get('DOCKS', [])
    dock_info = next((d for d in docks if d['name'] == dock_name), None)
    dock_lat = dock_info['lat'] if dock_info else 19.9833
    dock_lng = dock_info['lng'] if dock_info else 72.7333

    trip = Trip(
        boat_id=boat.id,
        departure_time=datetime.utcnow(),
        estimated_return=datetime.utcnow() + timedelta(hours=hours),
        dock_name=dock_name,
        dock_lat=dock_lat,
        dock_lng=dock_lng,
        status='active'
    )
    db.session.add(trip)
    boat.status = 'at_sea'
    db.session.commit()

    # Generate ML predictions
    PredictionService.generate_predictions(trip.id)

    flash(f'Trip started from {dock_name}! Predictions generated.', 'success')
    return redirect(url_for('boats.detail', boat_id=boat_id))


@boats_bp.route('/<int:boat_id>/end-trip', methods=['POST'])
@login_required
def end_trip(boat_id):
    boat = Boat.query.get_or_404(boat_id)
    if boat.owner_id != current_user.id:
        flash('Only the boat owner can end trips.', 'danger')
        return redirect(url_for('boats.detail', boat_id=boat_id))

    active_trip = Trip.query.filter(
        Trip.boat_id == boat_id,
        Trip.status.in_(['active', 'returning'])
    ).first()

    if not active_trip:
        flash('No active trip found.', 'warning')
        return redirect(url_for('boats.detail', boat_id=boat_id))

    # Record actual catches
    species_list = request.form.getlist('species[]')
    quantities = request.form.getlist('quantity[]')
    grades = request.form.getlist('grade[]')

    for species, qty, grade in zip(species_list, quantities, grades):
        qty_val = float(qty) if qty else 0
        if qty_val > 0:
            catch = ActualCatch(
                trip_id=active_trip.id,
                fish_species=species,
                quantity_kg=qty_val,
                quality_grade=grade or 'A'
            )
            db.session.add(catch)

    active_trip.status = 'completed'
    active_trip.actual_return = datetime.utcnow()
    boat.status = 'docked'
    db.session.commit()

    flash('Trip completed! Catch data recorded.', 'success')
    return redirect(url_for('boats.detail', boat_id=boat_id))
