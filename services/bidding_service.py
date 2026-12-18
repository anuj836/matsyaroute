from datetime import datetime, timedelta
from models.database import db, Bid, Trip, CatchPrediction, User
from sqlalchemy import and_


class BiddingService:
    """Manages the bidding system for predicted catches."""
    
    @staticmethod
    def place_bid(trip_id, bidder_id, fish_species, quantity_kg, price_per_kg):
        """Place a new bid on a trip's predicted catch."""
        trip = Trip.query.get(trip_id)
        if not trip or trip.status not in ['active', 'returning']:
            return None, 'Trip is not available for bidding'
        
        # Check if species is in predictions
        prediction = CatchPrediction.query.filter_by(
            trip_id=trip_id, fish_species=fish_species
        ).first()
        
        if not prediction:
            return None, f'No prediction available for {fish_species} on this trip'
        
        # Check quantity doesn't exceed predicted amount
        existing_accepted = db.session.query(
            db.func.sum(Bid.quantity_kg)
        ).filter(
            Bid.trip_id == trip_id,
            Bid.fish_species == fish_species,
            Bid.status == 'accepted'
        ).scalar() or 0
        
        available_qty = prediction.predicted_qty_kg - existing_accepted
        if quantity_kg > available_qty:
            return None, f'Only {available_qty:.1f} kg available (predicted: {prediction.predicted_qty_kg:.1f} kg, already bid: {existing_accepted:.1f} kg)'
        
        # Create bid
        bid = Bid(
            trip_id=trip_id,
            bidder_id=bidder_id,
            fish_species=fish_species,
            quantity_kg=quantity_kg,
            price_per_kg=price_per_kg,
            total_amount=round(quantity_kg * price_per_kg, 2),
            status='pending',
            expires_at=datetime.utcnow() + timedelta(hours=4)
        )
        db.session.add(bid)
        db.session.commit()
        
        return bid, None
    
    @staticmethod
    def accept_bid(bid_id, owner_id):
        """Accept a bid (only the boat owner can accept)."""
        bid = Bid.query.get(bid_id)
        if not bid:
            return None, 'Bid not found'
        
        trip = Trip.query.get(bid.trip_id)
        from models.database import Boat
        boat = Boat.query.get(trip.boat_id)
        
        if boat.owner_id != owner_id:
            return None, 'Only the boat owner can accept bids'
        
        if bid.status != 'pending':
            return None, f'Bid is already {bid.status}'
        
        bid.status = 'accepted'
        db.session.commit()
        
        return bid, None
    
    @staticmethod
    def reject_bid(bid_id, owner_id):
        """Reject a bid."""
        bid = Bid.query.get(bid_id)
        if not bid:
            return None, 'Bid not found'
        
        trip = Trip.query.get(bid.trip_id)
        from models.database import Boat
        boat = Boat.query.get(trip.boat_id)
        
        if boat.owner_id != owner_id:
            return None, 'Only the boat owner can reject bids'
        
        if bid.status != 'pending':
            return None, f'Bid is already {bid.status}'
        
        bid.status = 'rejected'
        db.session.commit()
        
        return bid, None
    
    @staticmethod
    def get_active_bids_for_trip(trip_id):
        """Get all active bids for a trip."""
        bids = Bid.query.filter(
            Bid.trip_id == trip_id,
            Bid.status.in_(['pending', 'accepted'])
        ).order_by(Bid.price_per_kg.desc()).all()
        return [b.to_dict() for b in bids]
    
    @staticmethod
    def get_marketplace_trips():
        """Get all trips available for bidding with their predictions."""
        trips = Trip.query.filter(
            Trip.status.in_(['active', 'returning'])
        ).order_by(Trip.estimated_return.asc()).all()
        
        result = []
        for trip in trips:
            trip_dict = trip.to_dict()
            trip_dict['predictions'] = [p.to_dict() for p in trip.predictions.all()]
            trip_dict['bids'] = [b.to_dict() for b in trip.bids.filter(Bid.status.in_(['pending', 'accepted'])).all()]
            from models.database import Boat
            boat = Boat.query.get(trip.boat_id)
            trip_dict['boat'] = boat.to_dict() if boat else None
            result.append(trip_dict)
        
        return result
    
    @staticmethod
    def expire_old_bids():
        """Expire bids that have passed their expiry time."""
        expired = Bid.query.filter(
            Bid.status == 'pending',
            Bid.expires_at < datetime.utcnow()
        ).all()
        
        for bid in expired:
            bid.status = 'expired'
        
        db.session.commit()
        return len(expired)
    
    @staticmethod
    def get_market_prices():
        """Get average market prices per species from recent bids."""
        from sqlalchemy import func
        
        prices = db.session.query(
            Bid.fish_species,
            func.avg(Bid.price_per_kg).label('avg_price'),
            func.min(Bid.price_per_kg).label('min_price'),
            func.max(Bid.price_per_kg).label('max_price'),
            func.count(Bid.id).label('bid_count')
        ).filter(
            Bid.status.in_(['accepted', 'pending']),
            Bid.created_at >= datetime.utcnow() - timedelta(days=7)
        ).group_by(Bid.fish_species).all()
        
        # Default prices if no bids exist
        default_prices = {
            'Pomfret': 600, 'Surmai (Seer Fish)': 800,
            'Bombil (Bombay Duck)': 200, 'Rawas (Indian Salmon)': 700,
            'Bangda (Mackerel)': 150, 'Prawns': 500,
            'Crabs': 400, 'Squid': 350,
            'Mandeli (Anchovy)': 100, 'Halwa (Black Pomfret)': 500
        }
        
        result = {}
        for species, default_price in default_prices.items():
            matching = [p for p in prices if p.fish_species == species]
            if matching:
                p = matching[0]
                result[species] = {
                    'avg_price': round(p.avg_price, 2),
                    'min_price': round(p.min_price, 2),
                    'max_price': round(p.max_price, 2),
                    'bid_count': p.bid_count
                }
            else:
                result[species] = {
                    'avg_price': default_price,
                    'min_price': default_price * 0.8,
                    'max_price': default_price * 1.3,
                    'bid_count': 0
                }
        
        return result
