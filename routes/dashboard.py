"""Dashboard routes for MatsyaRoute."""
from flask import Blueprint, render_template, redirect, url_for
from flask_login import login_required, current_user
from models.database import db, Boat, Trip, Bid, ColdChainTruck, DispatchOrder, CatchPrediction
from services.weather_service import WeatherService
from services.bidding_service import BiddingService
from services.logistics_service import LogisticsService

dashboard_bp = Blueprint('dashboard', __name__)


@dashboard_bp.route('/')
@login_required
def index():
    if current_user.role == 'fisherman':
        return redirect(url_for('dashboard.fisherman'))
    elif current_user.role == 'distributor':
        return redirect(url_for('dashboard.distributor'))
    elif current_user.role == 'logistics':
        return redirect(url_for('dashboard.logistics'))
    return redirect(url_for('dashboard.fisherman'))


@dashboard_bp.route('/fisherman')
@login_required
def fisherman():
    boats = Boat.query.filter_by(owner_id=current_user.id).all()
    boat_ids = [b.id for b in boats]

    active_trips = Trip.query.filter(
        Trip.boat_id.in_(boat_ids),
        Trip.status.in_(['active', 'returning'])
    ).all()

    trip_ids = [t.id for t in active_trips]
    recent_bids = Bid.query.filter(
        Bid.trip_id.in_(trip_ids)
    ).order_by(Bid.created_at.desc()).limit(20).all()

    # Attach predictions to trips
    for trip in active_trips:
        trip._predictions = CatchPrediction.query.filter_by(trip_id=trip.id).all()
        trip._bids = Bid.query.filter_by(trip_id=trip.id).order_by(Bid.price_per_kg.desc()).all()

    weather = WeatherService.get_current_conditions()

    accepted_bids = Bid.query.filter(
        Bid.trip_id.in_(trip_ids), Bid.status == 'accepted'
    ).all()
    stats = {
        'boats': len(boats),
        'active_trips': len(active_trips),
        'pending_bids': sum(1 for b in recent_bids if b.status == 'pending'),
        'revenue': sum(b.total_amount for b in accepted_bids),
    }

    return render_template('dashboard/fisherman.html',
                           boats=boats, active_trips=active_trips,
                           recent_bids=recent_bids, weather=weather, stats=stats)


@dashboard_bp.route('/distributor')
@login_required
def distributor():
    my_bids = Bid.query.filter_by(bidder_id=current_user.id)\
        .order_by(Bid.created_at.desc()).limit(30).all()
    marketplace_trips = BiddingService.get_marketplace_trips()
    market_prices = BiddingService.get_market_prices()

    stats = {
        'active_bids': sum(1 for b in my_bids if b.status == 'pending'),
        'won_bids': sum(1 for b in my_bids if b.status == 'accepted'),
        'total_spent': sum(b.total_amount for b in my_bids if b.status == 'accepted'),
        'avg_price': (sum(b.price_per_kg for b in my_bids) / len(my_bids)) if my_bids else 0,
    }

    return render_template('dashboard/distributor.html',
                           my_bids=my_bids, marketplace_trips=marketplace_trips,
                           market_prices=market_prices, stats=stats)


@dashboard_bp.route('/logistics')
@login_required
def logistics():
    fleet = LogisticsService.get_fleet_status()
    active_orders = LogisticsService.get_active_orders()

    # Accepted bids without dispatch orders
    accepted_bids = Bid.query.filter_by(status='accepted').all()
    pending_bids = []
    for bid in accepted_bids:
        existing = DispatchOrder.query.filter_by(bid_id=bid.id).first()
        if not existing or existing.status == 'cancelled':
            pending_bids.append(bid)

    from datetime import datetime, timedelta
    today_start = datetime.utcnow().replace(hour=0, minute=0, second=0)
    deliveries_today = DispatchOrder.query.filter(
        DispatchOrder.status == 'delivered',
        DispatchOrder.actual_delivery >= today_start
    ).count()

    stats = {
        'total_trucks': fleet['total'],
        'available_trucks': fleet['available'],
        'active_orders': len(active_orders),
        'deliveries_today': deliveries_today,
    }

    return render_template('dashboard/logistics.html',
                           fleet=fleet, active_orders=active_orders,
                           pending_bids=pending_bids, stats=stats)
