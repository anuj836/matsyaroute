import math
from datetime import datetime, timedelta
from models.database import db, ColdChainTruck, DispatchOrder, Bid, Trip, Boat, Dock


class LogisticsService:
    """Manages cold-chain truck dispatch and routing."""
    
    @staticmethod
    def haversine_distance(lat1, lng1, lat2, lng2):
        """Calculate distance between two points in km."""
        R = 6371  # Earth radius in km
        lat1, lng1, lat2, lng2 = map(math.radians, [lat1, lng1, lat2, lng2])
        dlat = lat2 - lat1
        dlng = lng2 - lng1
        a = math.sin(dlat/2)**2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlng/2)**2
        c = 2 * math.asin(math.sqrt(a))
        return R * c
    
    @staticmethod
    def find_nearest_truck(dock_lat, dock_lng, min_capacity_kg=0):
        """Find the nearest available cold-chain truck to a dock."""
        trucks = ColdChainTruck.query.filter_by(status='available').all()
        
        if not trucks:
            return None, None
        
        nearest = None
        min_distance = float('inf')
        
        for truck in trucks:
            if truck.capacity_kg < min_capacity_kg:
                continue
            if truck.current_lat and truck.current_lng:
                dist = LogisticsService.haversine_distance(
                    dock_lat, dock_lng, truck.current_lat, truck.current_lng
                )
                if dist < min_distance:
                    min_distance = dist
                    nearest = truck
        
        if nearest is None and trucks:
            # Fallback: return first available truck regardless of position
            nearest = trucks[0]
            min_distance = 50  # assume 50km default
        
        return nearest, round(min_distance, 1) if nearest else None
    
    @staticmethod
    def estimate_travel_time(distance_km, avg_speed_kmph=40):
        """Estimate travel time in minutes."""
        if distance_km is None:
            return 60  # default 1 hour
        return round((distance_km / avg_speed_kmph) * 60)
    
    @staticmethod
    def dispatch_truck(bid_id, truck_id=None):
        """Dispatch a cold-chain truck for an accepted bid."""
        bid = Bid.query.get(bid_id)
        if not bid or bid.status != 'accepted':
            return None, 'Bid must be accepted before dispatch'
        
        # Check if already dispatched
        existing = DispatchOrder.query.filter_by(bid_id=bid_id).first()
        if existing and existing.status != 'cancelled':
            return None, 'A dispatch order already exists for this bid'
        
        trip = Trip.query.get(bid.trip_id)
        boat = Boat.query.get(trip.boat_id)
        
        dock_lat = trip.dock_lat or 19.9833
        dock_lng = trip.dock_lng or 72.7333
        dock_name = trip.dock_name or 'Unknown Dock'
        
        if truck_id:
            truck = ColdChainTruck.query.get(truck_id)
            if not truck or truck.status != 'available':
                return None, 'Selected truck is not available'
            distance = LogisticsService.haversine_distance(
                dock_lat, dock_lng, truck.current_lat or dock_lat, truck.current_lng or dock_lng
            )
        else:
            truck, distance = LogisticsService.find_nearest_truck(
                dock_lat, dock_lng, min_capacity_kg=bid.quantity_kg
            )
            if not truck:
                return None, 'No available trucks found'
        
        travel_time_min = LogisticsService.estimate_travel_time(distance)
        
        # Calculate pickup time (truck should arrive before boat)
        boat_eta = trip.estimated_return or (datetime.utcnow() + timedelta(hours=2))
        pickup_time = boat_eta - timedelta(minutes=15)  # arrive 15 min before boat
        
        # Bidder's delivery location
        bidder = bid.bidder
        delivery_address = bidder.location or 'Mumbai Seafood Market'
        
        # Create dispatch order
        order = DispatchOrder(
            bid_id=bid_id,
            truck_id=truck.id,
            pickup_dock=dock_name,
            pickup_time=pickup_time,
            delivery_address=delivery_address,
            estimated_delivery=pickup_time + timedelta(minutes=travel_time_min + 90),  # loading + travel
            status='scheduled'
        )
        
        # Update truck status
        truck.status = 'en_route'
        
        db.session.add(order)
        db.session.commit()
        
        return order, None
    
    @staticmethod
    def auto_dispatch_accepted_bids():
        """Automatically dispatch trucks for all accepted bids without dispatch orders."""
        accepted_bids = Bid.query.filter_by(status='accepted').all()
        dispatched = []
        
        for bid in accepted_bids:
            existing = DispatchOrder.query.filter_by(bid_id=bid.id).first()
            if existing and existing.status != 'cancelled':
                continue
            
            order, error = LogisticsService.dispatch_truck(bid.id)
            if order:
                dispatched.append(order)
        
        return dispatched
    
    @staticmethod
    def update_order_status(order_id, new_status):
        """Update a dispatch order status."""
        order = DispatchOrder.query.get(order_id)
        if not order:
            return None, 'Order not found'
        
        valid_transitions = {
            'scheduled': ['en_route', 'cancelled'],
            'en_route': ['loading', 'cancelled'],
            'loading': ['delivered', 'cancelled'],
            'delivered': [],
            'cancelled': []
        }
        
        if new_status not in valid_transitions.get(order.status, []):
            return None, f'Cannot transition from {order.status} to {new_status}'
        
        order.status = new_status
        
        if new_status == 'delivered':
            order.actual_delivery = datetime.utcnow()
            order.truck.status = 'available'
        elif new_status == 'cancelled':
            order.truck.status = 'available'
        
        db.session.commit()
        return order, None
    
    @staticmethod
    def get_fleet_status():
        """Get overview of all trucks and their status."""
        trucks = ColdChainTruck.query.all()
        return {
            'total': len(trucks),
            'available': sum(1 for t in trucks if t.status == 'available'),
            'en_route': sum(1 for t in trucks if t.status == 'en_route'),
            'loading': sum(1 for t in trucks if t.status == 'loading'),
            'delivering': sum(1 for t in trucks if t.status == 'delivering'),
            'offline': sum(1 for t in trucks if t.status == 'offline'),
            'trucks': trucks
        }
    
    @staticmethod
    def get_active_orders():
        """Get all non-completed dispatch orders."""
        orders = DispatchOrder.query.filter(
            DispatchOrder.status.in_(['scheduled', 'en_route', 'loading'])
        ).order_by(DispatchOrder.pickup_time.asc()).all()
        return orders
