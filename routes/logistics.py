"""Logistics and cold-chain dispatch routes for MatsyaRoute."""
from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from models.database import db, ColdChainTruck, DispatchOrder, Bid, Trip
from services.logistics_service import LogisticsService

logistics_bp = Blueprint('logistics', __name__)


@logistics_bp.route('/dispatch')
@login_required
def dispatch():
    active_orders = LogisticsService.get_active_orders()

    accepted_bids = Bid.query.filter_by(status='accepted').all()
    pending_bids = []
    for bid in accepted_bids:
        existing = DispatchOrder.query.filter_by(bid_id=bid.id).first()
        if not existing or existing.status == 'cancelled':
            bid._trip = Trip.query.get(bid.trip_id)
            pending_bids.append(bid)

    trucks = ColdChainTruck.query.filter_by(status='available').all()

    return render_template('logistics/dispatch.html',
                           active_orders=active_orders,
                           pending_bids=pending_bids,
                           available_trucks=trucks)


@logistics_bp.route('/trucks')
@login_required
def trucks():
    all_trucks = ColdChainTruck.query.all()
    return render_template('logistics/trucks.html', trucks=all_trucks)


@logistics_bp.route('/trucks/add', methods=['GET', 'POST'])
@login_required
def add_truck():
    if current_user.role != 'logistics':
        flash('Only logistics providers can add trucks.', 'warning')
        return redirect(url_for('logistics.trucks'))

    if request.method == 'POST':
        truck = ColdChainTruck(
            vehicle_number=request.form.get('vehicle_number', '').strip(),
            driver_name=request.form.get('driver_name', '').strip(),
            driver_phone=request.form.get('driver_phone', '').strip(),
            capacity_kg=float(request.form.get('capacity_kg', 2000)),
            current_lat=float(request.form.get('current_lat', 0)) or None,
            current_lng=float(request.form.get('current_lng', 0)) or None,
            temperature=float(request.form.get('temperature', -18)),
            status='available',
            operator_id=current_user.id
        )
        db.session.add(truck)
        db.session.commit()
        flash(f'Truck {truck.vehicle_number} added!', 'success')
        return redirect(url_for('logistics.trucks'))

    return render_template('logistics/add_truck.html')


@logistics_bp.route('/dispatch/<int:bid_id>', methods=['POST'])
@login_required
def dispatch_truck(bid_id):
    truck_id = request.form.get('truck_id')
    truck_id = int(truck_id) if truck_id else None

    order, error = LogisticsService.dispatch_truck(bid_id, truck_id)
    if error:
        flash(error, 'danger')
    else:
        flash(f'Truck {order.truck.vehicle_number} dispatched to {order.pickup_dock}!', 'success')

    return redirect(url_for('logistics.dispatch'))


@logistics_bp.route('/orders/<int:order_id>/update', methods=['POST'])
@login_required
def update_order(order_id):
    new_status = request.form.get('status', '')
    order, error = LogisticsService.update_order_status(order_id, new_status)
    if error:
        flash(error, 'danger')
    else:
        flash(f'Order #{order.id} updated to {new_status}.', 'success')
    return redirect(url_for('logistics.dispatch'))


@logistics_bp.route('/orders')
@login_required
def orders():
    all_orders = DispatchOrder.query.order_by(DispatchOrder.created_at.desc()).all()
    return render_template('logistics/orders.html', orders=all_orders)
