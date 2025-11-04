import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots

# Page configuration
st.set_page_config(
    page_title="Planet's Fever Chart - Climate Dashboard",
    page_icon="🌍",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for better styling
st.markdown("""
    <style>
    .main-header {
        font-size: 2.5rem;
        font-weight: bold;
        color: #1f77b4;
        text-align: center;
        margin-bottom: 1rem;
    }
    .sub-header {
        font-size: 1.2rem;
        color: #666;
        text-align: center;
        margin-bottom: 2rem;
    }
    </style>
""", unsafe_allow_html=True)

def load_data():
    """Load and process the temperature anomaly data"""
    try:
        df = pd.read_csv('GLB.Ts+dSST.csv', skiprows=1)
        df.columns = [c.strip() for c in df.columns]
        
        # Filter valid years
        df = df[df["Year"].astype(str).str.match(r"^\d{4}$", na=False)].copy()
        df["Year"] = df["Year"].astype(int)
        
        # Process annual mean (J-D)
        df["J-D"] = pd.to_numeric(df["J-D"], errors="coerce")
        df = df.dropna(subset=["J-D"]).copy()
        df = df[df["Year"] >= 1880]
        df = df.rename(columns={"J-D": "Anomaly"})
        
        # Calculate rolling means for smoothing
        df['Anomaly_5yr'] = df['Anomaly'].rolling(window=5, center=True, min_periods=1).mean()
        df['Anomaly_10yr'] = df['Anomaly'].rolling(window=10, center=True, min_periods=1).mean()
        
        # Calculate absolute temperature (using baseline)
        BASELINE_C = 14.0
        df["Absolute_Temp"] = BASELINE_C + df["Anomaly"]
        
        # Process seasonal data
        months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", 
                 "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
        seasonal_cols = ["DJF", "MAM", "JJA", "SON"]
        
        for col in seasonal_cols:
            df[col] = pd.to_numeric(df[col], errors="coerce")
        
        # Process monthly data
        for month in months:
            df[month] = pd.to_numeric(df[month], errors="coerce")
        
        return df, months, seasonal_cols
    except Exception as e:
        st.error(f"Error loading data: {str(e)}")
        return None, None, None

# Load data
df, months, seasonal_cols = load_data()

if df is not None:
    # Main title
    st.markdown('<h1 class="main-header">🌍 Planet\'s Fever Chart — Climate Data Storytelling</h1>', unsafe_allow_html=True)
    st.markdown('<p class="sub-header">Global Temperature Anomaly Analysis (NASA GISTEMP Data)</p>', unsafe_allow_html=True)
    
    # Sidebar controls
    st.sidebar.header("📊 Dashboard Controls")
    
    # Year range selector
    min_year = int(df['Year'].min())
    max_year = int(df['Year'].max())
    
    year_range = st.sidebar.slider(
        "Select Year Range",
        min_value=min_year,
        max_value=max_year,
        value=(min_year, max_year),
        step=1
    )
    
    # Filter data by year range
    filtered_df = df[(df['Year'] >= year_range[0]) & (df['Year'] <= year_range[1])].copy()
    
    # Smoothing option
    smoothing = st.sidebar.selectbox(
        "Smoothing Window",
        options=[("None", 0), ("5-year", 5), ("10-year", 10)],
        format_func=lambda x: x[0],
        index=2
    )
    smooth_window = smoothing[1]
    
    # Threshold line
    threshold_option = st.sidebar.selectbox(
        "Temperature Threshold",
        options=[("None", None), ("+1.5°C", 1.5), ("+2.0°C", 2.0)],
        format_func=lambda x: x[0],
        index=1
    )
    threshold_value = threshold_option[1]
    
    # Calculate smoothed data if needed
    if smooth_window > 0:
        filtered_df['Smoothed'] = filtered_df['Anomaly'].rolling(
            window=smooth_window, center=True, min_periods=1
        ).mean()
    else:
        filtered_df['Smoothed'] = np.nan
    
    # Main tabs
    tab1, tab2 = st.tabs([
        "🌡️ Absolute Temperature", 
        "🍂 Seasonal Anomalies", 
    ])

    with tab1:
        st.header("Global Temperature Anomaly — The Planet's Fever Chart")
        st.markdown("""
        This chart shows the global temperature anomaly relative to the 1951–1980 baseline.
        Positive values indicate warming, while negative values indicate cooling.
        """)
        
        # Create the fever chart
        fig = go.Figure()
        
        # Annual anomaly line
        fig.add_trace(go.Scatter(
            x=filtered_df['Year'],
            y=filtered_df['Anomaly'],
            mode='lines',
            name='Annual Anomaly',
            line=dict(color='firebrick', width=2),
            hovertemplate='Year: %{x}<br>Anomaly: %{y:.2f}°C<extra></extra>'
        ))
        
        # Smoothed line
        if filtered_df['Smoothed'].notna().any():
            fig.add_trace(go.Scatter(
                x=filtered_df['Year'],
                y=filtered_df['Smoothed'],
                mode='lines',
                name=f'{smooth_window}-year Smooth',
                line=dict(color='black', width=3),
                hovertemplate='Year: %{x}<br>Smoothed: %{y:.2f}°C<extra></extra>'
            ))
        
        # Reference lines
        fig.add_hline(
            y=0,
            line_dash="dash",
            line_color="gray",
            annotation_text="1951–1980 Baseline",
            annotation_position="right"
        )
        
        if threshold_value is not None:
            fig.add_hline(
                y=threshold_value,
                line_dash="dot",
                line_color="blue",
                annotation_text=f"+{threshold_value}°C Target",
                annotation_position="top left"
            )
        
        # Highlight latest year
        if not filtered_df.empty:
            last_row = filtered_df.iloc[-1]
            fig.add_trace(go.Scatter(
                x=[last_row['Year']],
                y=[last_row['Anomaly']],
                mode='markers+text',
                marker=dict(size=12, color='red'),
                text=[f"{last_row['Anomaly']:.2f}°C"],
                textposition="top center",
                name="Latest Year",
                showlegend=False,
                hovertemplate=f"Year: {last_row['Year']}<br>Anomaly: {last_row['Anomaly']:.2f}°C<extra></extra>"
            ))
        
        fig.update_layout(
            title="Temperature Anomaly (°C) vs 1951–1980 Baseline",
            xaxis_title="Year",
            yaxis_title="Temperature Anomaly (°C)",
            template="plotly_white",
            height=500,
            hovermode='x unified',
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1)
        )
        
        st.plotly_chart(fig, use_container_width=True)
        
        # Key statistics
        col1, col2, col3, col4 = st.columns(4)
        with col1:
            st.metric("Latest Year", f"{int(last_row['Year'])}")
        with col2:
            st.metric("Latest Anomaly", f"{last_row['Anomaly']:.2f}°C")
        with col3:
            max_anomaly = filtered_df['Anomaly'].max()
            max_year = filtered_df.loc[filtered_df['Anomaly'].idxmax(), 'Year']
            st.metric("Maximum Anomaly", f"{max_anomaly:.2f}°C", f"({int(max_year)})")
        with col4:
            min_anomaly = filtered_df['Anomaly'].min()
            min_year = filtered_df.loc[filtered_df['Anomaly'].idxmin(), 'Year']
            st.metric("Minimum Anomaly", f"{min_anomaly:.2f}°C", f"({int(min_year)})")
        
    with tab2:
        st.header("Seasonal Temperature Anomalies")
        fig = go.Figure()
        
        season_names = {
            "DJF": "Winter (DJF)",
            "MAM": "Spring (MAM)",
            "JJA": "Summer (JJA)",
            "SON": "Autumn (SON)"
        }
        
        colors = ['#1f77b4', '#ff7f0e', '#2ca02c', '#d62728']
        
        for i, (col, name) in enumerate(season_names.items()):
            season_data = filtered_df[['Year', col]].dropna()
            if not season_data.empty:
                fig.add_trace(go.Scatter(
                    x=season_data['Year'],
                    y=season_data[col],
                    mode='lines',
                    name=name,
                    line=dict(color=colors[i], width=2),
                    hovertemplate=f'{name}<br>Year: %{{x}}<br>Anomaly: %{{y:.2f}}°C<extra></extra>'
                ))
        
        fig.add_hline(y=0, line_dash="dash", line_color="gray")
        
        fig.update_layout(
            title="Seasonal Temperature Anomalies",
            xaxis_title="Year",
            yaxis_title="Temperature Anomaly (°C)",
            template="plotly_white",
            height=500,
            hovermode='x unified',
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1)
        )
        
        st.plotly_chart(fig, use_container_width=True)
        
        # Seasonal comparison
        st.subheader("Seasonal Comparison (Latest Complete Year)")
        latest_complete_year = filtered_df[filtered_df[seasonal_cols].notna().all(axis=1)]['Year'].max()
        if pd.notna(latest_complete_year):
            latest_seasonal = filtered_df[filtered_df['Year'] == latest_complete_year][seasonal_cols].iloc[0]
            
            fig_seasonal = go.Figure(data=[
                go.Bar(
                    x=[season_names.get(col, col) for col in seasonal_cols],
                    y=[latest_seasonal[col] for col in seasonal_cols],
                    marker_color=['#1f77b4', '#ff7f0e', '#2ca02c', '#d62728'],
                    text=[f"{latest_seasonal[col]:.2f}°C" for col in seasonal_cols],
                    textposition='outside'
                )
            ])
            
            fig_seasonal.update_layout(
                title=f"Seasonal Anomalies for {int(latest_complete_year)}",
                xaxis_title="Season",
                yaxis_title="Temperature Anomaly (°C)",
                template="plotly_white",
                height=400
            )
            
            fig_seasonal.add_hline(y=0, line_dash="dash", line_color="gray")
            
            st.plotly_chart(fig_seasonal, use_container_width=True)

else:
    st.error("Failed to load data. Please ensure the CSV file is available.")

