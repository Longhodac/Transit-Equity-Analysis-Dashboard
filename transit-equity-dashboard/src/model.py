"""
Transit Equity Risk Prediction Model
Trains a logistic regression model to identify high-risk routes based on
complaint density and demographic factors.
"""

import pandas as pd
import numpy as np
from pathlib import Path
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split, cross_val_score
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import roc_auc_score, classification_report, confusion_matrix
import joblib
import warnings
warnings.filterwarnings('ignore')

# Paths
BASE_DIR = Path(__file__).parent.parent
PROCESSED_DIR = BASE_DIR / "data" / "processed"
MODEL_DIR = BASE_DIR / "data" / "models"
MODEL_DIR.mkdir(parents=True, exist_ok=True)


def load_route_data() -> pd.DataFrame:
    """Load processed route metrics."""
    filepath = PROCESSED_DIR / "route_metrics.csv"
    if not filepath.exists():
        raise FileNotFoundError(
            f"Route metrics not found at {filepath}. Run ingest.py first."
        )
    return pd.read_csv(filepath)


def prepare_features(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.Series]:
    """
    Prepare features and target for modeling.

    Features:
    - est_route_length_km: Estimated route length
    - trips_per_day: Scheduled frequency
    - complaints_per_km: Complaint density
    - avg_pct_no_car: Transit dependence (no-car households)
    - avg_pct_low_income: Economic vulnerability

    Target:
    - high_risk: Binary flag for routes in top 30% by complaints

    Returns:
        Tuple of (features DataFrame, target Series)
    """
    # Define features
    feature_cols = [
        'est_route_length_km',
        'trips_per_day',
        'complaints_per_km',
        'avg_pct_no_car',
        'avg_pct_low_income'
    ]

    # Check which features exist
    available_features = [c for c in feature_cols if c in df.columns]
    missing_features = set(feature_cols) - set(available_features)

    if missing_features:
        print(f"Warning: Missing features will be imputed: {missing_features}")

    # Fill missing features with 0 or median
    for col in feature_cols:
        if col not in df.columns:
            df[col] = 0

    # Create target: high-risk = top 30% by complaints
    complaint_threshold = df['complaints_count'].quantile(0.70)
    df['high_risk'] = (df['complaints_count'] >= complaint_threshold).astype(int)

    # Filter to routes with some activity (at least 1 stop or trip)
    active_routes = df[(df['num_stops'] > 0) | (df['trips_per_day'] > 0)].copy()

    if len(active_routes) < 10:
        print("Warning: Few active routes found, using all routes")
        active_routes = df.copy()

    # Handle missing values
    X = active_routes[feature_cols].copy()
    X = X.fillna(X.median())

    # Replace infinities
    X = X.replace([np.inf, -np.inf], 0)

    y = active_routes['high_risk']

    print(f"\nDataset prepared:")
    print(f"  Total routes: {len(X)}")
    print(f"  High-risk routes: {y.sum()} ({100*y.mean():.1f}%)")
    print(f"  Features: {feature_cols}")

    return X, y, active_routes


def train_model(X: pd.DataFrame, y: pd.Series) -> tuple:
    """
    Train logistic regression model with cross-validation.

    Returns:
        Tuple of (model, scaler, metrics_dict)
    """
    print("\nTraining Logistic Regression model...")

    # Split data
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.25, random_state=42, stratify=y
    )

    # Scale features
    scaler = StandardScaler()
    X_train_scaled = scaler.fit_transform(X_train)
    X_test_scaled = scaler.transform(X_test)

    # Train model
    model = LogisticRegression(
        random_state=42,
        max_iter=1000,
        class_weight='balanced'  # Handle class imbalance
    )
    model.fit(X_train_scaled, y_train)

    # Cross-validation
    cv_scores = cross_val_score(
        model, X_train_scaled, y_train,
        cv=5, scoring='roc_auc'
    )

    # Predictions
    y_pred = model.predict(X_test_scaled)
    y_prob = model.predict_proba(X_test_scaled)[:, 1]

    # Metrics
    try:
        auc = roc_auc_score(y_test, y_prob)
    except ValueError:
        auc = 0.5  # Default if only one class in test set

    metrics = {
        'auc': auc,
        'cv_auc_mean': cv_scores.mean(),
        'cv_auc_std': cv_scores.std(),
        'accuracy': (y_pred == y_test).mean()
    }

    # Print results
    print(f"\nModel Performance:")
    print(f"  Test AUC: {metrics['auc']:.3f}")
    print(f"  CV AUC: {metrics['cv_auc_mean']:.3f} (+/- {metrics['cv_auc_std']:.3f})")
    print(f"  Accuracy: {metrics['accuracy']:.3f}")

    print(f"\nClassification Report:")
    print(classification_report(y_test, y_pred, target_names=['Low Risk', 'High Risk']))

    # Feature importance
    feature_importance = pd.DataFrame({
        'feature': X.columns,
        'coefficient': model.coef_[0],
        'abs_coefficient': np.abs(model.coef_[0])
    }).sort_values('abs_coefficient', ascending=False)

    print(f"\nFeature Importance (by coefficient magnitude):")
    for _, row in feature_importance.iterrows():
        direction = "+" if row['coefficient'] > 0 else "-"
        print(f"  {direction} {row['feature']}: {row['coefficient']:.3f}")

    return model, scaler, metrics, feature_importance


def generate_predictions(
    model: LogisticRegression,
    scaler: StandardScaler,
    X: pd.DataFrame,
    routes_df: pd.DataFrame
) -> pd.DataFrame:
    """
    Generate risk predictions for all routes.

    Returns:
        DataFrame with route_id and predicted risk probability
    """
    X_scaled = scaler.transform(X)
    probabilities = model.predict_proba(X_scaled)[:, 1]
    predictions = model.predict(X_scaled)

    results = routes_df[['route_id', 'route_short_name', 'route_long_name']].copy()
    results['prob_high_risk'] = probabilities
    results['predicted_high_risk'] = predictions

    # Risk category
    results['risk_category'] = pd.cut(
        results['prob_high_risk'],
        bins=[0, 0.33, 0.66, 1.0],
        labels=['Low', 'Medium', 'High']
    )

    return results


def main():
    """Run the full modeling pipeline."""
    print("=" * 60)
    print("Transit Equity Risk Model Training")
    print("=" * 60)

    # Load data
    routes_df = load_route_data()
    print(f"Loaded {len(routes_df)} routes")

    # Prepare features
    X, y, active_routes = prepare_features(routes_df.copy())

    # Check for sufficient data
    if len(X) < 20:
        print("\nWarning: Small dataset. Model may not generalize well.")

    if y.nunique() < 2:
        print("\nError: Target variable has only one class. Cannot train classifier.")
        print("This may happen if all routes have similar complaint counts.")
        print("Adjusting threshold...")

        # Try median instead of 70th percentile
        median_complaints = routes_df['complaints_count'].median()
        routes_df['high_risk'] = (routes_df['complaints_count'] > median_complaints).astype(int)
        X, y, active_routes = prepare_features(routes_df.copy())

    # Train model
    model, scaler, metrics, feature_importance = train_model(X, y)

    # Generate predictions for all routes
    predictions = generate_predictions(model, scaler, X, active_routes)

    # Save outputs
    print("\nSaving model artifacts...")

    # Save model and scaler
    joblib.dump(model, MODEL_DIR / "risk_model.pkl")
    joblib.dump(scaler, MODEL_DIR / "scaler.pkl")
    print(f"  Saved: risk_model.pkl, scaler.pkl")

    # Save predictions
    predictions.to_csv(PROCESSED_DIR / "route_predictions.csv", index=False)
    print(f"  Saved: route_predictions.csv ({len(predictions)} routes)")

    # Save feature importance
    feature_importance.to_csv(PROCESSED_DIR / "feature_importance.csv", index=False)
    print(f"  Saved: feature_importance.csv")

    # Save metrics
    metrics_df = pd.DataFrame([metrics])
    metrics_df.to_csv(PROCESSED_DIR / "model_metrics.csv", index=False)
    print(f"  Saved: model_metrics.csv")

    # Summary statistics
    print("\n" + "=" * 60)
    print("Model Summary")
    print("=" * 60)

    high_risk_routes = predictions[predictions['predicted_high_risk'] == 1]
    print(f"\nHigh-risk routes identified: {len(high_risk_routes)}")

    if len(high_risk_routes) > 0:
        print("\nTop 10 highest-risk routes:")
        top_10 = predictions.nlargest(10, 'prob_high_risk')[
            ['route_short_name', 'route_long_name', 'prob_high_risk', 'risk_category']
        ]
        for _, row in top_10.iterrows():
            print(f"  Route {row['route_short_name']}: {row['prob_high_risk']:.1%} risk "
                  f"({row['risk_category']}) - {row['route_long_name'][:40]}")

    print("\n" + "=" * 60)
    print("Model training complete!")
    print("=" * 60)


if __name__ == "__main__":
    main()
