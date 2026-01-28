"""
Transit Equity Data Ingestion Pipeline
Loads, cleans, and joins 311 complaints, GTFS transit data, and Census tract data.
Outputs processed CSVs for modeling and dashboard visualization.
"""

import pandas as pd
import geopandas as gpd
import numpy as np
from pathlib import Path
from shapely import wkt
from shapely.geometry import Point
import warnings
warnings.filterwarnings('ignore')

# Paths configuration
BASE_DIR = Path(__file__).parent.parent
RAW_DATA_DIR = BASE_DIR.parent / "data"  # ../data relative to transit-equity-dashboard
PROCESSED_DIR = BASE_DIR / "data" / "processed"

# Ensure output directory exists
PROCESSED_DIR.mkdir(parents=True, exist_ok=True)


def load_311_complaints(min_year: int = 2024) -> gpd.GeoDataFrame:
    """
    Load and filter 311 Get It Done complaints.

    Args:
        min_year: Minimum year to include (default 2024)

    Returns:
        GeoDataFrame with transit-related complaints
    """
    print(f"Loading 311 complaints (filtering {min_year}+)...")

    filepath = RAW_DATA_DIR / "get_it_done_requests_open_datasd.csv"
    df = pd.read_csv(filepath, low_memory=False)

    # Parse dates
    df['date_requested'] = pd.to_datetime(df['date_requested'], errors='coerce')
    df['year'] = df['date_requested'].dt.year

    # Filter by year
    df = df[df['year'] >= min_year].copy()
    print(f"  Records after year filter: {len(df):,}")

    # Transit-related service types (based on actual data exploration)
    transit_services = [
        'Pothole',
        'Traffic Engineering',  # Includes traffic signals
        'Pavement Maintenance',
        'Street Light Maintenance',
        'Sidewalk Repair Issue',
        'ROW Maintenance'  # Right-of-way maintenance
    ]

    df = df[df['service_name'].isin(transit_services)].copy()
    print(f"  Records after service filter: {len(df):,}")

    # Drop records without valid coordinates
    df = df.dropna(subset=['lat', 'lng'])
    df = df[(df['lat'] != 0) & (df['lng'] != 0)]
    df = df[(df['lat'] > 32) & (df['lat'] < 34)]  # San Diego bounds
    df = df[(df['lng'] > -118) & (df['lng'] < -116)]
    print(f"  Records with valid coordinates: {len(df):,}")

    # Create GeoDataFrame
    geometry = [Point(xy) for xy in zip(df['lng'], df['lat'])]
    gdf = gpd.GeoDataFrame(df, geometry=geometry, crs="EPSG:4326")

    # Select relevant columns
    cols = ['service_request_id', 'date_requested', 'service_name',
            'lat', 'lng', 'council_district', 'comm_plan_name', 'geometry']
    gdf = gdf[[c for c in cols if c in gdf.columns]]

    return gdf


def load_gtfs_data() -> tuple[pd.DataFrame, gpd.GeoDataFrame]:
    """
    Load GTFS transit data (routes and stops).

    Returns:
        Tuple of (routes_df, stops_gdf)
    """
    print("Loading GTFS transit data...")

    gtfs_dir = RAW_DATA_DIR / "google_transit"

    # Load routes
    routes_df = pd.read_csv(gtfs_dir / "routes.txt")
    print(f"  Routes loaded: {len(routes_df):,}")

    # Load stops
    stops_df = pd.read_csv(gtfs_dir / "stops.txt")
    stops_df = stops_df.dropna(subset=['stop_lat', 'stop_lon'])
    stops_df['stop_id'] = stops_df['stop_id'].astype(str)  # Ensure consistent type

    # Create stops GeoDataFrame
    geometry = [Point(xy) for xy in zip(stops_df['stop_lon'], stops_df['stop_lat'])]
    stops_gdf = gpd.GeoDataFrame(stops_df, geometry=geometry, crs="EPSG:4326")
    print(f"  Stops loaded: {len(stops_gdf):,}")

    # Load trips for route-stop mapping
    trips_df = pd.read_csv(gtfs_dir / "trips.txt")
    stop_times_df = pd.read_csv(gtfs_dir / "stop_times.txt")
    stop_times_df['stop_id'] = stop_times_df['stop_id'].astype(str)  # Match type

    # Create route-stop mapping
    trip_routes = trips_df[['trip_id', 'route_id']].drop_duplicates()
    stop_trips = stop_times_df[['trip_id', 'stop_id']].drop_duplicates()
    route_stops = stop_trips.merge(trip_routes, on='trip_id')[['route_id', 'stop_id']].drop_duplicates()

    # Add route info to stops
    stops_gdf = stops_gdf.merge(route_stops, on='stop_id', how='left')

    # Calculate stops per route (proxy for route length)
    route_stop_counts = route_stops.groupby('route_id').size().reset_index(name='num_stops')
    routes_df = routes_df.merge(route_stop_counts, on='route_id', how='left')
    routes_df['num_stops'] = routes_df['num_stops'].fillna(0).astype(int)

    # Estimate route length from stop count (avg ~0.5km between stops)
    routes_df['est_route_length_km'] = routes_df['num_stops'] * 0.5

    # Calculate scheduled frequency (trips per day estimate)
    trips_per_route = trips_df.groupby('route_id').size().reset_index(name='trips_per_day')
    routes_df = routes_df.merge(trips_per_route, on='route_id', how='left')
    routes_df['trips_per_day'] = routes_df['trips_per_day'].fillna(0).astype(int)

    return routes_df, stops_gdf


def load_census_tracts() -> gpd.GeoDataFrame:
    """
    Load Census tract data with geometry and demographics.
    Note: If demographic data is missing, synthetic data is generated for demonstration.

    Returns:
        GeoDataFrame with tract geometries and demographic indicators
    """
    print("Loading Census tract data...")

    filepath = RAW_DATA_DIR / "Census_Tracts_20260128.csv"
    df = pd.read_csv(filepath)

    # Parse WKT geometry
    df['geometry'] = df['the_geom'].apply(wkt.loads)
    gdf = gpd.GeoDataFrame(df, geometry='geometry', crs="EPSG:4326")

    # Use CT as tract identifier
    gdf['tract_id'] = gdf['CT'].astype(str)
    print(f"  Census tracts loaded: {len(gdf):,}")

    # Check if demographic columns exist; if not, generate synthetic data
    # (Real implementation would join with ACS data)
    if 'median_income' not in gdf.columns:
        print("  Generating synthetic demographic data for demonstration...")
        np.random.seed(42)

        # Generate realistic income distribution (San Diego median ~$90k)
        gdf['median_income'] = np.random.lognormal(mean=11.3, sigma=0.4, size=len(gdf))
        gdf['median_income'] = gdf['median_income'].clip(25000, 250000).astype(int)

        # No-car households (higher in urban/low-income areas)
        # Inverse relationship with income
        income_percentile = gdf['median_income'].rank(pct=True)
        base_no_car = 0.15 - (income_percentile * 0.12)  # 3-15% range
        noise = np.random.normal(0, 0.02, len(gdf))
        gdf['pct_no_car'] = (base_no_car + noise).clip(0.02, 0.25)

        # Low income flag (below county median)
        gdf['pct_low_income'] = (gdf['median_income'] < gdf['median_income'].median()).astype(float)
        # Make it a percentage for more granularity
        income_rank = 1 - gdf['median_income'].rank(pct=True)
        gdf['pct_low_income'] = income_rank.clip(0, 1)

    cols = ['tract_id', 'median_income', 'pct_no_car', 'pct_low_income', 'geometry']
    return gdf[cols]


def spatial_join_complaints_to_tracts(
    complaints_gdf: gpd.GeoDataFrame,
    tracts_gdf: gpd.GeoDataFrame
) -> gpd.GeoDataFrame:
    """
    Spatially join complaints to Census tracts.

    Args:
        complaints_gdf: GeoDataFrame of 311 complaints
        tracts_gdf: GeoDataFrame of Census tracts

    Returns:
        Complaints GeoDataFrame with tract information
    """
    print("Spatial joining complaints to Census tracts...")

    # Ensure same CRS
    complaints_gdf = complaints_gdf.to_crs("EPSG:4326")
    tracts_gdf = tracts_gdf.to_crs("EPSG:4326")

    # Spatial join
    joined = gpd.sjoin(complaints_gdf, tracts_gdf, how='left', predicate='within')
    print(f"  Complaints matched to tracts: {joined['tract_id'].notna().sum():,}")

    return joined


def compute_route_metrics(
    complaints_gdf: gpd.GeoDataFrame,
    stops_gdf: gpd.GeoDataFrame,
    routes_df: pd.DataFrame,
    buffer_meters: float = 200
) -> pd.DataFrame:
    """
    Compute complaints per route by buffering stops.

    Args:
        complaints_gdf: Complaints with tract info
        stops_gdf: Transit stops with route_id
        routes_df: Route information
        buffer_meters: Buffer around stops to capture nearby complaints

    Returns:
        DataFrame with route-level metrics
    """
    print(f"Computing route metrics (buffer={buffer_meters}m)...")

    # Drop any index columns from previous spatial joins
    drop_cols = [c for c in complaints_gdf.columns if c.startswith('index_')]
    complaints_clean = complaints_gdf.drop(columns=drop_cols, errors='ignore').copy()

    drop_cols_stops = [c for c in stops_gdf.columns if c.startswith('index_')]
    stops_clean = stops_gdf.drop(columns=drop_cols_stops, errors='ignore').copy()

    # Project to meters for buffering
    complaints_proj = complaints_clean.to_crs("EPSG:2230")  # CA State Plane Zone 6 (feet)
    stops_proj = stops_clean.to_crs("EPSG:2230")

    # Convert buffer to feet (EPSG:2230 uses feet)
    buffer_feet = buffer_meters * 3.28084

    # Buffer stops
    stops_proj['buffer'] = stops_proj.geometry.buffer(buffer_feet)
    stops_buffered = stops_proj.set_geometry('buffer')

    # Count complaints near each stop
    complaints_near_stops = gpd.sjoin(
        complaints_proj,
        stops_buffered[['stop_id', 'route_id', 'buffer']].set_geometry('buffer'),
        how='inner',
        predicate='within'
    )

    # Aggregate by route
    route_complaints = complaints_near_stops.groupby('route_id').agg(
        complaints_count=('service_request_id', 'nunique'),
        pothole_count=('service_name', lambda x: (x == 'Pothole').sum()),
        traffic_count=('service_name', lambda x: (x == 'Traffic Engineering').sum())
    ).reset_index()

    # Merge with route info
    route_metrics = routes_df.merge(route_complaints, on='route_id', how='left')
    route_metrics['complaints_count'] = route_metrics['complaints_count'].fillna(0).astype(int)
    route_metrics['pothole_count'] = route_metrics['pothole_count'].fillna(0).astype(int)
    route_metrics['traffic_count'] = route_metrics['traffic_count'].fillna(0).astype(int)

    # Compute complaints per km
    route_metrics['complaints_per_km'] = np.where(
        route_metrics['est_route_length_km'] > 0,
        route_metrics['complaints_count'] / route_metrics['est_route_length_km'],
        0
    )

    print(f"  Routes with complaints: {(route_metrics['complaints_count'] > 0).sum()}")

    return route_metrics


def compute_tract_equity(
    complaints_gdf: gpd.GeoDataFrame,
    tracts_gdf: gpd.GeoDataFrame
) -> gpd.GeoDataFrame:
    """
    Compute equity scores per Census tract.

    Equity score combines:
    - % no-car households (transit dependence)
    - Complaint density (service needs)
    - Income level (economic vulnerability)

    Returns:
        GeoDataFrame with tract equity metrics
    """
    print("Computing tract equity scores...")

    # Count complaints per tract
    tract_complaints = complaints_gdf.groupby('tract_id').agg(
        complaints_count=('service_request_id', 'nunique'),
        pothole_count=('service_name', lambda x: (x == 'Pothole').sum())
    ).reset_index()

    # Merge with tract data
    tract_equity = tracts_gdf.merge(tract_complaints, on='tract_id', how='left')
    tract_equity['complaints_count'] = tract_equity['complaints_count'].fillna(0).astype(int)
    tract_equity['pothole_count'] = tract_equity['pothole_count'].fillna(0).astype(int)

    # Normalize for equity score
    tract_equity['complaints_norm'] = (
        tract_equity['complaints_count'] / tract_equity['complaints_count'].max()
    ).fillna(0)

    # Equity score: higher = more vulnerable / underserved
    # Weighted combination of transit dependence, complaints, and low income
    tract_equity['equity_score'] = (
        0.4 * tract_equity['pct_no_car'] / tract_equity['pct_no_car'].max() +
        0.3 * tract_equity['complaints_norm'] +
        0.3 * tract_equity['pct_low_income']
    ).clip(0, 1)

    # Categorize
    tract_equity['equity_category'] = pd.cut(
        tract_equity['equity_score'],
        bins=[0, 0.33, 0.66, 1.0],
        labels=['Low Priority', 'Medium Priority', 'High Priority']
    )

    print(f"  High priority tracts: {(tract_equity['equity_category'] == 'High Priority').sum()}")

    return tract_equity


def main():
    """Run the full ingestion pipeline."""
    print("=" * 60)
    print("Transit Equity Data Ingestion Pipeline")
    print("=" * 60)

    # Load data sources
    complaints_gdf = load_311_complaints(min_year=2024)
    routes_df, stops_gdf = load_gtfs_data()
    tracts_gdf = load_census_tracts()

    # Spatial join complaints to tracts
    complaints_with_tracts = spatial_join_complaints_to_tracts(complaints_gdf, tracts_gdf)

    # Compute route-level metrics
    route_metrics = compute_route_metrics(complaints_with_tracts, stops_gdf, routes_df)

    # Add tract demographic info to routes (average across stops)
    stops_with_tracts = spatial_join_complaints_to_tracts(
        stops_gdf[['stop_id', 'route_id', 'geometry']],
        tracts_gdf
    )
    route_demographics = stops_with_tracts.groupby('route_id').agg(
        avg_pct_no_car=('pct_no_car', 'mean'),
        avg_pct_low_income=('pct_low_income', 'mean'),
        avg_median_income=('median_income', 'mean')
    ).reset_index()
    route_metrics = route_metrics.merge(route_demographics, on='route_id', how='left')

    # Fill NaN demographics with median
    for col in ['avg_pct_no_car', 'avg_pct_low_income', 'avg_median_income']:
        route_metrics[col] = route_metrics[col].fillna(route_metrics[col].median())

    # Compute tract equity
    tract_equity = compute_tract_equity(complaints_with_tracts, tracts_gdf)

    # Save outputs
    print("\nSaving processed data...")

    # Route metrics (no geometry)
    route_cols = [
        'route_id', 'route_short_name', 'route_long_name', 'route_type',
        'num_stops', 'est_route_length_km', 'trips_per_day',
        'complaints_count', 'pothole_count', 'traffic_count', 'complaints_per_km',
        'avg_pct_no_car', 'avg_pct_low_income', 'avg_median_income'
    ]
    route_out = route_metrics[[c for c in route_cols if c in route_metrics.columns]]
    route_out.to_csv(PROCESSED_DIR / "route_metrics.csv", index=False)
    print(f"  Saved: route_metrics.csv ({len(route_out)} routes)")

    # Tract equity (with geometry for mapping)
    tract_cols = [
        'tract_id', 'median_income', 'pct_no_car', 'pct_low_income',
        'complaints_count', 'pothole_count', 'equity_score', 'equity_category', 'geometry'
    ]
    tract_out = tract_equity[[c for c in tract_cols if c in tract_equity.columns]]
    tract_out.to_file(PROCESSED_DIR / "tract_equity.geojson", driver='GeoJSON')
    # Also save CSV without geometry
    tract_out.drop(columns=['geometry']).to_csv(PROCESSED_DIR / "tract_equity.csv", index=False)
    print(f"  Saved: tract_equity.geojson & tract_equity.csv ({len(tract_out)} tracts)")

    # Save complaints for dashboard
    complaints_out = complaints_with_tracts[['service_request_id', 'date_requested',
                                              'service_name', 'lat', 'lng', 'tract_id']]
    complaints_out.to_csv(PROCESSED_DIR / "complaints_processed.csv", index=False)
    print(f"  Saved: complaints_processed.csv ({len(complaints_out)} complaints)")

    print("\n" + "=" * 60)
    print("Ingestion complete!")
    print("=" * 60)


if __name__ == "__main__":
    main()
