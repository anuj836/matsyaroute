"""Train/retrain the MatsyaRoute catch prediction ML model."""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))

from models.ml_predictor import CatchPredictor
from services.weather_service import WeatherService


def main():
    print("🧠 Training MatsyaRoute Catch Prediction Model")
    print("=" * 50)

    predictor = CatchPredictor()

    print("\n📊 Generating synthetic training data...")
    print("   Based on Palghar/Dahanu coast seasonal patterns")

    metrics = predictor.train_models()

    print(f"\n📈 Model Performance:")
    print(f"{'Species':<25} {'MAE (kg)':<12} {'R² Score':<10}")
    print("-" * 47)
    for species, m in metrics.items():
        print(f"{species:<25} {m['mae']:<12} {m['r2']:<10}")

    # Feature importances
    print("\n🔍 Top Feature Importances:")
    model_metrics = predictor.get_model_metrics()
    for species, m in list(model_metrics.items())[:3]:
        print(f"\n  {species}:")
        sorted_f = sorted(m['feature_importances'].items(), key=lambda x: x[1], reverse=True)
        for feat, imp in sorted_f[:5]:
            bar = '█' * int(imp * 50)
            print(f"    {feat:<22} {imp:.3f} {bar}")

    # Sample prediction
    print("\n🎯 Sample Prediction (Current Conditions):")
    weather = WeatherService.get_current_conditions()
    print(f"   {weather['temperature']}°C, Wind: {weather['wind_speed']} km/h, "
          f"Waves: {weather['wave_height']}m, {weather['conditions']}")

    predictions = predictor.predict_catch(weather, boat_capacity=500, trip_duration_hours=10)
    print(f"\n   {'Species':<25} {'Predicted (kg)':<16} {'Confidence'}")
    print("   " + "-" * 53)
    for p in predictions:
        conf_bar = '●' * int(p['confidence'] * 10) + '○' * (10 - int(p['confidence'] * 10))
        print(f"   {p['species']:<25} {p['predicted_qty_kg']:<16.1f} {p['confidence']:.0%} {conf_bar}")

    print("\n✅ Model saved to ml_models/catch_models.pkl")


if __name__ == '__main__':
    main()
