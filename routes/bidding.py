"""Bidding marketplace routes for MatsyaRoute."""
from flask import Blueprint, render_template, redirect, url_for, flash, request, current_app
from flask_login import login_required, current_user
from models.database import db, Trip, CatchPrediction, Bid, Boat
from services.bidding_service import BiddingService
from services.logistics_service import LogisticsService
from services.weather_service import WeatherService

bidding_bp = Blueprint('bidding', __name__)


@bidding_bp.route('/marketplace')
@login_required
def marketplace():
    trips = BiddingService.get_marketplace_trips()
    market_prices = BiddingService.get_market_prices()
    return render_template('bidding/marketplace.html',
                           trips=trips, market_prices=market_prices)


@bidding_bp.route('/trip/<int:trip_id>')
@login_required
def trip_detail(trip_id):
    trip = Trip.query.get_or_404(trip_id)
    predictions = CatchPrediction.query.filter_by(trip_id=trip_id).all()
    bids = Bid.query.filter_by(trip_id=trip_id).order_by(Bid.price_per_kg.desc()).all()
    boat = Boat.query.get(trip.boat_id)
    weather = WeatherService.get_current_conditions(
        trip.dock_lat or 19.9833, trip.dock_lng or 72.7333
    )
    market_prices = BiddingService.get_market_prices()
    species = current_app.config.get('FISH_SPECIES', [])

    return render_template('bidding/trip_detail.html',
                           trip=trip, predictions=predictions, bids=bids,
                           boat=boat, weather=weather,
                           market_prices=market_prices, species=species)


@bidding_bp.route('/place/<int:trip_id>', methods=['POST'])
@login_required
def place_bid(trip_id):
    if current_user.role != 'distributor':
        flash('Only distributors can place bids.', 'warning')
        return redirect(url_for('bidding.trip_detail', trip_id=trip_id))

    fish_species = request.form.get('fish_species', '')
    quantity_kg = float(request.form.get('quantity_kg', 0))
    price_per_kg = float(request.form.get('price_per_kg', 0))

    if quantity_kg <= 0 or price_per_kg <= 0:
        flash('Quantity and price must be positive.', 'danger')
        return redirect(url_for('bidding.trip_detail', trip_id=trip_id))

    bid, error = BiddingService.place_bid(
        trip_id, current_user.id, fish_species, quantity_kg, price_per_kg
    )

    if error:
        flash(error, 'danger')
    else:
        flash(f'Bid placed: {quantity_kg} kg of {fish_species} at ₹{price_per_kg}/kg (Total: ₹{bid.total_amount:,.2f})', 'success')

    return redirect(url_for('bidding.trip_detail', trip_id=trip_id))


@bidding_bp.route('/<int:bid_id>/accept', methods=['POST'])
@login_required
def accept_bid(bid_id):
    bid, error = BiddingService.accept_bid(bid_id, current_user.id)
    if error:
        flash(error, 'danger')
    else:
        flash(f'Bid accepted! ₹{bid.total_amount:,.2f} for {bid.quantity_kg} kg {bid.fish_species}', 'success')
        # Auto-dispatch cold-chain truck
        order, dispatch_err = LogisticsService.dispatch_truck(bid_id)
        if order:
            flash(f'🚛 Cold-chain truck {order.truck.vehicle_number} dispatched to {order.pickup_dock}!', 'info')
        elif dispatch_err:
            flash(f'Dispatch note: {dispatch_err}', 'warning')

    trip_id = bid.trip_id if bid else request.form.get('trip_id', 1)
    return redirect(url_for('bidding.trip_detail', trip_id=trip_id))


@bidding_bp.route('/<int:bid_id>/reject', methods=['POST'])
@login_required
def reject_bid(bid_id):
    bid, error = BiddingService.reject_bid(bid_id, current_user.id)
    if error:
        flash(error, 'danger')
    else:
        flash('Bid rejected.', 'info')

    trip_id = bid.trip_id if bid else request.form.get('trip_id', 1)
    return redirect(url_for('bidding.trip_detail', trip_id=trip_id))


@bidding_bp.route('/my-bids')
@login_required
def my_bids():
    bids = Bid.query.filter_by(bidder_id=current_user.id)\
        .order_by(Bid.created_at.desc()).all()
    return render_template('bidding/my_bids.html', bids=bids)
