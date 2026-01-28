"""
Transit Equity & Service Reliability Dashboard
A Streamlit application for analyzing transit complaints by route and census tract,
with equity-focused insights for SANDAG decision-making.
"""

import streamlit as st
import pandas as pd
import geopandas as gpd
import numpy as np
import folium
from streamlit_folium import st_folium
import plotly.express as px
import plotly.graph_objects as go
from pathlib import Path
import joblib

# Page configuration
st.set_page_config(
    page_title="Transit Equity Dashboard",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Paths
BASE_DIR = Path(__file__).parent.parent
PROCESSED_DIR = BASE_DIR / "data" / "processed"
MODEL_DIR = BASE_DIR / "data" / "models"


@st.cache_data
def load_data():
    """Load all processed data files."""
    data = {}

    route_path = PROCESSED_DIR / "route_metrics.csv"
    if route_path.exists():
        data['routes'] = pd.read_csv(route_path)

    pred_path = PROCESSED_DIR / "route_predictions.csv"
    if pred_path.exists():
        data['predictions'] = pd.read_csv(pred_path)

    tract_geojson = PROCESSED_DIR / "tract_equity.geojson"
    tract_csv = PROCESSED_DIR / "tract_equity.csv"
    if tract_geojson.exists():
        data['tracts_geo'] = gpd.read_file(tract_geojson)
    if tract_csv.exists():
        data['tracts'] = pd.read_csv(tract_csv)

    complaints_path = PROCESSED_DIR / "complaints_processed.csv"
    if complaints_path.exists():
        data['complaints'] = pd.read_csv(complaints_path)

    fi_path = PROCESSED_DIR / "feature_importance.csv"
    if fi_path.exists():
        data['feature_importance'] = pd.read_csv(fi_path)

    metrics_path = PROCESSED_DIR / "model_metrics.csv"
    if metrics_path.exists():
        data['metrics'] = pd.read_csv(metrics_path)

    return data


def create_tract_map(tracts_geo: gpd.GeoDataFrame, metric: str = 'equity_score'):
    """Create a folium choropleth map of Census tracts."""
    center = [32.7157, -117.1611]

    m = folium.Map(
        location=center,
        zoom_start=11,
        tiles='CartoDB positron'
    )

    if metric == 'equity_score':
        fill_color = 'YlOrRd'
        legend_name = 'Equity Priority Score'
    elif metric == 'complaints_count':
        fill_color = 'Blues'
        legend_name = 'Complaint Count'
    else:
        fill_color = 'Greens'
        legend_name = metric

    folium.Choropleth(
        geo_data=tracts_geo.__geo_interface__,
        name='choropleth',
        data=tracts_geo,
        columns=['tract_id', metric],
        key_on='feature.properties.tract_id',
        fill_color=fill_color,
        fill_opacity=0.7,
        line_opacity=0.2,
        legend_name=legend_name,
        nan_fill_color='white'
    ).add_to(m)

    style_function = lambda x: {
        'fillColor': '#ffffff',
        'color': '#000000',
        'fillOpacity': 0.1,
        'weight': 0.1
    }
    highlight_function = lambda x: {
        'fillColor': '#000000',
        'color': '#000000',
        'fillOpacity': 0.50,
        'weight': 0.1
    }

    info = folium.features.GeoJson(
        tracts_geo,
        style_function=style_function,
        control=False,
        highlight_function=highlight_function,
        tooltip=folium.features.GeoJsonTooltip(
            fields=['tract_id', 'equity_score', 'complaints_count', 'pct_no_car'],
            aliases=['Tract ID:', 'Equity Score:', 'Complaints:', 'Percent No Car:'],
            style="background-color: white; color: #333333; font-family: arial; font-size: 12px; padding: 10px;"
        )
    )
    m.add_child(info)

    folium.LayerControl().add_to(m)

    return m


def page_overview(data: dict):
    """Overview page with key statistics and map."""
    st.title("Transit Equity and Service Reliability Dashboard")

    st.markdown(
        "This dashboard helps identify which San Diego transit routes and neighborhoods "
        "need the most attention based on infrastructure complaints and community demographics."
    )

    st.markdown("---")

    col1, col2, col3, col4 = st.columns(4)

    if 'complaints' in data:
        complaints_df = data['complaints']
        col1.metric("Total Complaints Since 2024", f"{len(complaints_df):,}")

    if 'routes' in data:
        routes_df = data['routes']
        col2.metric("Transit Routes Analyzed", f"{len(routes_df):,}")

    if 'tracts' in data:
        tracts_df = data['tracts']
        high_priority = tracts_df[tracts_df['equity_category'] == 'High Priority']
        col3.metric("High Priority Neighborhoods", f"{len(high_priority):,}")

    if 'predictions' in data:
        preds_df = data['predictions']
        high_risk = preds_df[preds_df['predicted_high_risk'] == 1]
        col4.metric("High Risk Routes", f"{len(high_risk):,}")

    st.markdown("---")

    st.subheader("Neighborhood Equity Map")

    st.markdown(
        "The map below shows San Diego Census tracts colored by their equity priority score. "
        "Darker colors indicate neighborhoods where transit investments may have the greatest impact."
    )

    with st.expander("Learn more about how this score is calculated"):
        st.markdown("""
        The equity priority score combines three factors to identify underserved communities:

        **Transit Dependence (40 percent weight):** The percentage of households in the area
        that do not have access to a car. These residents rely heavily on public transit for
        their daily transportation needs.

        **Infrastructure Complaints (30 percent weight):** The number of 311 service requests
        related to transit infrastructure like potholes, sidewalks, and traffic signals. More
        complaints may indicate areas with maintenance backlogs.

        **Economic Vulnerability (30 percent weight):** The percentage of households with
        lower incomes who may have fewer alternatives when transit service is unreliable.

        Neighborhoods with higher scores face a combination of high transit dependence and
        infrastructure challenges, making them priority candidates for service improvements.
        """)

    if 'tracts_geo' in data:
        metric_choice = st.selectbox(
            "Choose what to display on the map:",
            ['equity_score', 'complaints_count', 'pct_no_car'],
            format_func=lambda x: {
                'equity_score': 'Equity Priority Score',
                'complaints_count': 'Number of Complaints',
                'pct_no_car': 'Percent of Households Without a Car'
            }.get(x, x)
        )

        m = create_tract_map(data['tracts_geo'], metric_choice)
        st_folium(m, width=None, height=500, returned_objects=[])
    else:
        st.warning("Neighborhood data not found. Please run the data pipeline first.")

    st.markdown("---")
    st.subheader("Complaints by Category")

    st.markdown(
        "This chart shows the breakdown of infrastructure complaints by service type. "
        "Understanding which issues are most common helps prioritize maintenance efforts."
    )

    if 'complaints' in data:
        complaints_df = data['complaints']
        service_counts = complaints_df['service_name'].value_counts().reset_index()
        service_counts.columns = ['Service Type', 'Count']

        fig = px.bar(
            service_counts,
            x='Service Type',
            y='Count',
            color='Count',
            color_continuous_scale='Blues'
        )
        fig.update_layout(
            xaxis_tickangle=-45,
            showlegend=False,
            height=400
        )
        st.plotly_chart(fig, use_container_width=True)


def page_route_analysis(data: dict):
    """Route-level analysis page."""
    st.title("Route Risk Analysis")

    st.markdown(
        "This page helps you explore which transit routes face the highest risk of "
        "service reliability issues based on complaint history and the communities they serve."
    )

    st.markdown("---")

    if 'routes' not in data or 'predictions' not in data:
        st.warning("Route data not found. Please run the data pipeline first.")
        return

    routes_df = data['routes']
    preds_df = data['predictions']

    display_df = routes_df.merge(
        preds_df[['route_id', 'prob_high_risk', 'risk_category']],
        on='route_id',
        how='left'
    )

    if 'avg_pct_no_car' in display_df.columns:
        high_risk = display_df[display_df['risk_category'] == 'High']
        low_risk = display_df[display_df['risk_category'] == 'Low']

        if len(high_risk) > 0 and len(low_risk) > 0:
            hr_no_car = high_risk['avg_pct_no_car'].mean()
            lr_no_car = low_risk['avg_pct_no_car'].mean()
            ratio = hr_no_car / lr_no_car if lr_no_car > 0 else 1

            st.info(
                f"An important finding from our analysis: High-risk routes serve neighborhoods "
                f"with {ratio:.1f} times more car-free households than low-risk routes. This "
                f"suggests that infrastructure problems disproportionately affect the communities "
                f"that depend most on public transit."
            )

    st.subheader("Explore Individual Routes")

    col1, col2 = st.columns([1, 2])

    with col1:
        risk_filter = st.multiselect(
            "Filter by risk level:",
            ['High', 'Medium', 'Low'],
            default=['High', 'Medium', 'Low']
        )

        filtered_df = display_df[display_df['risk_category'].isin(risk_filter)]

        route_options = filtered_df.apply(
            lambda x: f"Route {x['route_short_name']} - {x.get('route_long_name', '')[:30]}",
            axis=1
        ).tolist()

        if route_options:
            selected_route = st.selectbox("Select a route to view details:", route_options)
            selected_idx = route_options.index(selected_route)
            route_data = filtered_df.iloc[selected_idx]
        else:
            st.warning("No routes match the selected filters.")
            return

    with col2:
        st.markdown("### Route Details")

        risk_label = route_data.get('risk_category', 'Unknown')

        st.markdown(f"""
        **Route:** {route_data.get('route_short_name', 'N/A')} - {route_data.get('route_long_name', 'N/A')}

        | Metric | Value |
        |--------|-------|
        | Risk Level | {risk_label} ({route_data.get('prob_high_risk', 0):.1%} probability) |
        | Total Complaints | {route_data.get('complaints_count', 0):,.0f} |
        | Complaints per Kilometer | {route_data.get('complaints_per_km', 0):.2f} |
        | Estimated Route Length | {route_data.get('est_route_length_km', 0):.1f} km |
        | Daily Trips | {route_data.get('trips_per_day', 0):,.0f} |
        | Average Percent Without Car | {route_data.get('avg_pct_no_car', 0):.1%} |
        """)

    st.markdown("---")
    st.subheader("Comparing Routes by Risk Level")

    st.markdown(
        "The chart below shows the twenty routes with the highest predicted risk scores. "
        "Routes colored in red have the most urgent need for attention."
    )

    top_routes = display_df.nlargest(20, 'prob_high_risk')

    fig = px.bar(
        top_routes,
        x='route_short_name',
        y='prob_high_risk',
        color='risk_category',
        color_discrete_map={'High': '#e74c3c', 'Medium': '#f39c12', 'Low': '#27ae60'},
        labels={'route_short_name': 'Route', 'prob_high_risk': 'Risk Probability'},
        title='Twenty Highest Risk Routes'
    )
    fig.update_layout(xaxis_tickangle=-45, height=400)
    st.plotly_chart(fig, use_container_width=True)

    st.subheader("Relationship Between Complaints and Transit Dependence")

    st.markdown(
        "This scatter plot reveals an important pattern: routes that pass through neighborhoods "
        "with more car-free households tend to have more infrastructure complaints. Each dot "
        "represents a transit route, and larger dots indicate routes with more daily trips."
    )

    if 'avg_pct_no_car' in display_df.columns:
        fig = px.scatter(
            display_df,
            x='avg_pct_no_car',
            y='complaints_count',
            color='risk_category',
            color_discrete_map={'High': '#e74c3c', 'Medium': '#f39c12', 'Low': '#27ae60'},
            size='trips_per_day',
            hover_data=['route_short_name', 'route_long_name'],
            labels={
                'avg_pct_no_car': 'Percent of Households Without a Car (Average Along Route)',
                'complaints_count': 'Total Complaints',
                'trips_per_day': 'Daily Trips'
            },
            title='Infrastructure Complaints vs Transit Dependence by Route'
        )
        fig.update_layout(height=500)
        st.plotly_chart(fig, use_container_width=True)

    st.markdown("---")
    st.subheader("Complete Route Data")

    st.markdown("You can sort and filter this table to explore all routes in detail.")

    display_cols = [
        'route_short_name', 'route_long_name', 'risk_category', 'prob_high_risk',
        'complaints_count', 'complaints_per_km', 'trips_per_day', 'avg_pct_no_car'
    ]
    available_cols = [c for c in display_cols if c in display_df.columns]

    st.dataframe(
        display_df[available_cols].sort_values('prob_high_risk', ascending=False),
        use_container_width=True,
        height=400
    )


def page_model_explainer(data: dict):
    """Model explanation page for non-technical users."""
    st.title("Understanding the Risk Model")
    st.markdown("---")

    st.markdown("""
    ## How We Identify High-Risk Routes

    Our prediction model analyzes historical data to identify which transit routes are most
    likely to experience service reliability issues. The goal is to help planners prioritize
    maintenance resources where they will have the greatest impact.

    ### What factors does the model consider?

    The model looks at five key pieces of information about each route:
    """)

    col1, col2 = st.columns(2)

    with col1:
        st.markdown("""
        **Infrastructure Characteristics:**

        - **Route Length:** Longer routes have more infrastructure that needs to be maintained,
          including more road surface, more stops, and more equipment.

        - **Service Frequency:** Routes that run more trips each day experience more wear and
          tear on the surrounding infrastructure.

        - **Complaint Density:** The number of complaints per kilometer helps normalize for
          route length and identifies concentrated problem areas.
        """)

    with col2:
        st.markdown("""
        **Community Demographics:**

        - **Car-Free Households:** Routes serving areas where more residents lack car access
          serve populations with greater transit dependence.

        - **Income Levels:** Routes through lower-income areas serve communities that may have
          fewer transportation alternatives when service is disrupted.
        """)

    st.markdown("---")

    st.subheader("Which Factors Have the Biggest Impact?")

    st.markdown(
        "The chart below shows how much each factor influences the model's predictions. "
        "Longer bars mean the factor has a stronger effect on whether a route is classified "
        "as high risk."
    )

    if 'feature_importance' in data:
        fi_df = data['feature_importance'].copy()

        name_map = {
            'complaints_per_km': 'Complaint Density',
            'avg_pct_no_car': 'Transit Dependence',
            'avg_pct_low_income': 'Lower Income Area',
            'trips_per_day': 'Service Frequency',
            'est_route_length_km': 'Route Length'
        }
        fi_df['feature_name'] = fi_df['feature'].map(name_map).fillna(fi_df['feature'])

        fig = px.bar(
            fi_df.sort_values('abs_coefficient'),
            x='abs_coefficient',
            y='feature_name',
            orientation='h',
            color='coefficient',
            color_continuous_scale='RdBu_r',
            color_continuous_midpoint=0,
            labels={
                'abs_coefficient': 'Importance (Absolute Coefficient)',
                'feature_name': 'Factor',
                'coefficient': 'Direction'
            },
            title='Model Feature Importance'
        )
        fig.update_layout(height=350, showlegend=False)
        st.plotly_chart(fig, use_container_width=True)

        st.markdown("""
        **How to read this chart:**

        - Longer bars indicate factors that have more influence on the prediction
        - Red colors mean that higher values of that factor increase the risk score
        - Blue colors mean that higher values decrease the risk score
        """)
    else:
        st.info("Feature importance data is not available. Please run the model training script first.")

    st.markdown("---")

    st.subheader("How Accurate Is the Model?")

    if 'metrics' in data:
        metrics = data['metrics'].iloc[0]

        col1, col2, col3 = st.columns(3)
        col1.metric("AUC Score", f"{metrics.get('auc', 0):.2f}")
        col2.metric("Cross-Validation AUC", f"{metrics.get('cv_auc_mean', 0):.2f}")
        col3.metric("Overall Accuracy", f"{metrics.get('accuracy', 0):.1%}")

        st.markdown("""
        **What these numbers mean:**

        - **AUC Score:** This measures how well the model can tell the difference between
          high-risk and low-risk routes. A score of 1.0 would be perfect, while 0.5 would
          be no better than guessing. Our score indicates the model is quite effective.

        - **Cross-Validation AUC:** We tested the model on different subsets of the data to
          make sure it performs consistently. This score shows the average performance across
          those tests.

        - **Overall Accuracy:** This is the percentage of routes that the model classified
          correctly as either high-risk or low-risk.
        """)
    else:
        st.info("Model performance metrics are not available. Please run the model training script first.")

    st.markdown("---")

    st.subheader("Important Limitations to Consider")

    st.warning("""
    This model is designed to support decision-making, not replace human judgment.
    Please keep these limitations in mind:

    **Reporting Bias:** The 311 complaint data may not fully represent actual conditions.
    Some communities may be less likely to file complaints due to language barriers, lack
    of awareness about the 311 system, or distrust of government services. Low complaint
    counts in an area do not necessarily mean there are no problems.

    **Data Limitations:** The demographic information comes from Census tract averages,
    which may not capture variation within neighborhoods. Route-to-neighborhood matching
    uses a 200-meter buffer around stops, which is approximate.

    **Historical Patterns:** The model learns from past complaints, so it may not anticipate
    new types of problems or account for recent infrastructure improvements.

    We recommend combining these model insights with local knowledge, community input,
    and on-the-ground assessments when making resource allocation decisions.
    """)


def main():
    """Main application entry point."""
    st.sidebar.title("Navigation")
    st.sidebar.markdown("---")

    page = st.sidebar.radio(
        "Select a page:",
        ["Overview and Map", "Route Analysis", "Model Explainer"],
        index=0
    )

    st.sidebar.markdown("---")
    st.sidebar.markdown("""
    **Transit Equity Dashboard**

    An educational project exploring transit
    service reliability through an equity lens,
    helping identify where infrastructure
    investments can have the greatest positive
    impact on underserved communities.
    """)

    try:
        data = load_data()

        if not data:
            st.error("""
            No processed data was found. Please run the data pipeline first by executing
            the following commands in your terminal:

            ```
            cd transit-equity-dashboard
            python src/ingest.py
            python src/model.py
            ```
            """)
            return

    except Exception as e:
        st.error(f"There was an error loading the data: {e}")
        return

    if page == "Overview and Map":
        page_overview(data)
    elif page == "Route Analysis":
        page_route_analysis(data)
    elif page == "Model Explainer":
        page_model_explainer(data)


if __name__ == "__main__":
    main()
