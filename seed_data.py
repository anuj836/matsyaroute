"""Seed script to populate MatsyaRoute with demo data."""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))

from datetime import datetime, timedelta
import random
from app import create_app
from models.database import (db, User, Boat, Trip, CatchPrediction,
                              ActualCatch, Bid, ColdChainTruck, DispatchOrder, Dock)


def seed():
    app = create_app()
    with app.app_context():
        print("🌊 Seeding MatsyaRoute database...")
        db.drop_all()
        db.create_all()

        # === Docks ===
        docks_data = [
            ('Dahanu Jetty', 'Dahanu', 19.9833, 72.7333, 60),
            ('Uttan Landing', 'Uttan', 19.2833, 72.7833, 40),
            ('Arnala Jetty', 'Arnala', 19.4617, 72.7283, 50),
            ('Satpati Port', 'Satpati', 19.7167, 72.7000, 80),
            ('Kelwa Jetty', 'Kelwa', 19.5833, 72.7167, 35),
            ('Vasai Jetty', 'Vasai', 19.3667, 72.8000, 45),
        ]
        docks = []
        for name, loc, lat, lng, cap in docks_data:
            d = Dock(name=name, location=loc, lat=lat, lng=lng, capacity=cap)
            db.session.add(d); docks.append(d)
        print(f"  ✅ {len(docks)} docks")

        # === Users ===
        fishermen_data = [
            ('ramesh_patil', 'Ramesh Patil', 'ramesh@example.com', 'Dahanu', 19.9833, 72.7333),
            ('suresh_koli', 'Suresh Koli', 'suresh@example.com', 'Satpati', 19.7167, 72.7000),
            ('manoj_bhoir', 'Manoj Bhoir', 'manoj@example.com', 'Arnala', 19.4617, 72.7283),
            ('vikram_tandel', 'Vikram Tandel', 'vikram@example.com', 'Uttan', 19.2833, 72.7833),
            ('dinesh_waghmare', 'Dinesh Waghmare', 'dinesh@example.com', 'Vasai', 19.3667, 72.8000),
        ]
        fishermen = []
        for uname, fname, email, loc, lat, lng in fishermen_data:
            u = User(username=uname, email=email, role='fisherman', full_name=fname,
                     phone=f'+91 98{random.randint(10000000,99999999)}', location=loc, lat=lat, lng=lng)
            u.set_password('password123')
            db.session.add(u); fishermen.append(u)

        distributors_data = [
            ('fresh_catch_mumbai', 'Fresh Catch Trading Co.', 'freshcatch@example.com', 'Crawford Market, Mumbai', 18.9475, 72.8355),
            ('ocean_basket', 'Ocean Basket Seafood', 'ocean@example.com', 'Andheri West, Mumbai', 19.1365, 72.8296),
            ('coastal_foods', 'Coastal Foods Pvt Ltd', 'coastal@example.com', 'Vashi, Navi Mumbai', 19.0771, 72.9986),
            ('sea_to_table', 'Sea to Table Restaurant', 'sea2table@example.com', 'Bandra, Mumbai', 19.0596, 72.8295),
            ('pune_seafood', 'Pune Seafood Mart', 'pune@example.com', 'FC Road, Pune', 18.5204, 73.8567),
        ]
        distributors = []
        for uname, fname, email, loc, lat, lng in distributors_data:
            u = User(username=uname, email=email, role='distributor', full_name=fname,
                     phone=f'+91 98{random.randint(10000000,99999999)}', location=loc, lat=lat, lng=lng)
            u.set_password('password123')
            db.session.add(u); distributors.append(u)

        logistics_data = [
            ('coldchain_express', 'ColdChain Express Logistics', 'coldchain@example.com', 'Bhiwandi, Thane', 19.2967, 73.0631),
            ('arctic_transport', 'Arctic Transport Solutions', 'arctic@example.com', 'Thane West', 19.2183, 72.9781),
        ]
        logistics_users = []
        for uname, fname, email, loc, lat, lng in logistics_data:
            u = User(username=uname, email=email, role='logistics', full_name=fname,
                     phone=f'+91 98{random.randint(10000000,99999999)}', location=loc, lat=lat, lng=lng)
            u.set_password('password123')
            db.session.add(u); logistics_users.append(u)

        db.session.commit()
        print(f"  ✅ {len(fishermen)} fishermen, {len(distributors)} distributors, {len(logistics_users)} logistics")

        # === Boats ===
        boat_data = [
            ('Matsya Rani', 'MH-PLG-001', 500, 'Dahanu Jetty'),
            ('Samudra Shakti', 'MH-PLG-002', 750, 'Dahanu Jetty'),
            ('Sagar Mitra', 'MH-PLG-003', 300, 'Satpati Port'),
            ('Neel Laheri', 'MH-PLG-004', 600, 'Satpati Port'),
            ('Jalamitra', 'MH-PLG-005', 400, 'Arnala Jetty'),
            ('Varun Dev', 'MH-PLG-006', 800, 'Arnala Jetty'),
            ('Meen Sagari', 'MH-PLG-007', 350, 'Uttan Landing'),
            ('Sindhu Raja', 'MH-PLG-008', 550, 'Vasai Jetty'),
        ]
        boats = []
        for i, (name, reg, cap, dock) in enumerate(boat_data):
            owner = fishermen[i % len(fishermen)]
            dock_obj = next((d for d in docks if d.name == dock), docks[0])
            b = Boat(name=name, owner_id=owner.id, registration_number=reg,
                     capacity_kg=cap, home_dock=dock,
                     gps_lat=dock_obj.lat + random.uniform(-0.01, 0.01),
                     gps_lng=dock_obj.lng + random.uniform(-0.01, 0.01), status='docked')
            db.session.add(b); boats.append(b)
        db.session.commit()
        print(f"  ✅ {len(boats)} boats")

        # === Cold-Chain Trucks ===
        truck_data = [
            ('MH-04-CC-1001', 'Rajesh Kumar', '+91 9876543201', 2000, 19.9833, 72.7333),
            ('MH-04-CC-1002', 'Amit Sharma', '+91 9876543202', 1500, 19.7167, 72.7000),
            ('MH-04-CC-1003', 'Pradeep Singh', '+91 9876543203', 2500, 19.4617, 72.7283),
            ('MH-04-CC-1004', 'Sanjay Yadav', '+91 9876543204', 1800, 19.2833, 72.7833),
            ('MH-04-CC-1005', 'Vijay Patel', '+91 9876543205', 2000, 19.3667, 72.8000),
            ('MH-04-CC-1006', 'Ravi Desai', '+91 9876543206', 3000, 19.0596, 72.8295),
        ]
        trucks = []
        for i, (vn, driver, phone, cap, lat, lng) in enumerate(truck_data):
            t = ColdChainTruck(vehicle_number=vn, driver_name=driver, driver_phone=phone,
                               capacity_kg=cap, current_lat=lat, current_lng=lng,
                               temperature=round(-18 + random.uniform(-2, 2), 1),
                               status='available', operator_id=logistics_users[i % len(logistics_users)].id)
            db.session.add(t); trucks.append(t)
        db.session.commit()
        print(f"  ✅ {len(trucks)} cold-chain trucks")

        # === Active Trips with Predictions ===
        species_list = [
            'Pomfret', 'Surmai (Seer Fish)', 'Bombil (Bombay Duck)',
            'Rawas (Indian Salmon)', 'Bangda (Mackerel)', 'Prawns',
            'Crabs', 'Squid', 'Mandeli (Anchovy)', 'Halwa (Black Pomfret)'
        ]
        active_boats = random.sample(boats, 3)
        active_trips = []
        for boat in active_boats:
            dock_obj = next((d for d in docks if d.name == boat.home_dock), docks[0])
            hours_out = random.choice([4, 6, 8, 10])
            trip = Trip(boat_id=boat.id,
                        departure_time=datetime.utcnow() - timedelta(hours=hours_out),
                        estimated_return=datetime.utcnow() + timedelta(hours=random.randint(2, 6)),
                        dock_name=boat.home_dock, dock_lat=dock_obj.lat, dock_lng=dock_obj.lng,
                        status='active')
            db.session.add(trip); boat.status = 'at_sea'; active_trips.append(trip)
        db.session.commit()

        for trip in active_trips:
            for sp in random.sample(species_list, random.randint(4, 7)):
                db.session.add(CatchPrediction(trip_id=trip.id, fish_species=sp,
                    predicted_qty_kg=round(random.uniform(10, 150), 1),
                    confidence=round(random.uniform(0.55, 0.95), 2)))
        db.session.commit()
        print(f"  ✅ {len(active_trips)} active trips with predictions")

        # === Bids ===
        default_prices = {'Pomfret': 600, 'Surmai (Seer Fish)': 800, 'Bombil (Bombay Duck)': 200,
                          'Rawas (Indian Salmon)': 700, 'Bangda (Mackerel)': 150, 'Prawns': 500,
                          'Crabs': 400, 'Squid': 350, 'Mandeli (Anchovy)': 100, 'Halwa (Black Pomfret)': 500}
        bid_count = 0
        for trip in active_trips:
            preds = CatchPrediction.query.filter_by(trip_id=trip.id).all()
            for pred in random.sample(preds, min(3, len(preds))):
                bidder = random.choice(distributors)
                price = round(default_prices.get(pred.fish_species, 300) * random.uniform(0.85, 1.25), 2)
                qty = round(pred.predicted_qty_kg * random.uniform(0.3, 0.8), 1)
                db.session.add(Bid(trip_id=trip.id, bidder_id=bidder.id, fish_species=pred.fish_species,
                    quantity_kg=qty, price_per_kg=price, total_amount=round(qty * price, 2),
                    status=random.choice(['pending', 'pending', 'accepted']),
                    expires_at=datetime.utcnow() + timedelta(hours=4)))
                bid_count += 1
        db.session.commit()
        print(f"  ✅ {bid_count} bids")

        # === Completed Trips ===
        completed = []
        for boat in [b for b in boats if b.status == 'docked'][:3]:
            dock_obj = next((d for d in docks if d.name == boat.home_dock), docks[0])
            for days_ago in [1, 3, 5]:
                t = Trip(boat_id=boat.id,
                         departure_time=datetime.utcnow() - timedelta(days=days_ago, hours=14),
                         estimated_return=datetime.utcnow() - timedelta(days=days_ago, hours=4),
                         actual_return=datetime.utcnow() - timedelta(days=days_ago, hours=3),
                         dock_name=boat.home_dock, dock_lat=dock_obj.lat, dock_lng=dock_obj.lng,
                         status='completed')
                db.session.add(t); completed.append(t)
        db.session.commit()
        for t in completed:
            for sp in random.sample(species_list, random.randint(3, 6)):
                db.session.add(ActualCatch(trip_id=t.id, fish_species=sp,
                    quantity_kg=round(random.uniform(5, 120), 1),
                    quality_grade=random.choice(['A', 'A', 'B', 'A'])))
        db.session.commit()
        print(f"  ✅ {len(completed)} completed trips")

        # === Dispatch Orders ===
        accepted_bids = Bid.query.filter_by(status='accepted').all()
        dc = 0
        for bid in accepted_bids[:3]:
            trip = Trip.query.get(bid.trip_id)
            truck = random.choice([t for t in trucks if t.status == 'available'] or trucks)
            db.session.add(DispatchOrder(bid_id=bid.id, truck_id=truck.id,
                pickup_dock=trip.dock_name,
                pickup_time=trip.estimated_return - timedelta(minutes=15) if trip.estimated_return else datetime.utcnow(),
                delivery_address=bid.bidder.location or 'Mumbai',
                estimated_delivery=(trip.estimated_return or datetime.utcnow()) + timedelta(hours=2),
                status='scheduled'))
            truck.status = 'en_route'; dc += 1
        db.session.commit()
        print(f"  ✅ {dc} dispatch orders")

        print("\n🐟 Database seeded successfully!")
        print("\n📋 Demo Credentials (password: password123):")
        print("   Fisherman:   ramesh_patil")
        print("   Distributor: fresh_catch_mumbai")
        print("   Logistics:   coldchain_express")
        print(f"\n📊 Totals: {User.query.count()} users, {Boat.query.count()} boats, "
              f"{Trip.query.count()} trips, {Bid.query.count()} bids, {ColdChainTruck.query.count()} trucks")


if __name__ == '__main__':
    seed()
