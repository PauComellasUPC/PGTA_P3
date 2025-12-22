"""
create_advanced_interactive_map.py - Advanced interactive map with layer controls
Proyecto 3 - PGTA

Creates a single comprehensive map with:
- Trajectories grouped by runway (24L / 06R)
- Trajectories grouped by hour (04-05, 05-06, etc.) for time filtering
- Turn start points grouped by runway
- Noise monitor closest approach points for 24L only
- Interactive layer controls to toggle visibility
- Measurement tools and mouse position
"""

import sys
import os
import json
from datetime import datetime

# Add project root to sys.path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

import pandas as pd
import numpy as np
import constants

try:
    import folium
    from folium import plugins
    FOLIUM_AVAILABLE = True
except ImportError:
    FOLIUM_AVAILABLE = False
    print("Error: folium not installed. Install with: pip install folium")
    sys.exit(1)

from functions.geo_utils import xy_to_latlon, point_in_quadrilateral


def create_advanced_interactive_map(
    df_radar: pd.DataFrame,
    df_plan: pd.DataFrame,
    df_turns: pd.DataFrame = None,
    df_noise: pd.DataFrame = None,
    output_path: str = "Outputs/interactive_map.html"
):
    """
    Create comprehensive interactive map with layer controls.
    
    Features:
    - Trajectories separated by runway (24L / 06R)
    - Trajectories separated by hour (Time Interval Selection)
    - Turn start points separated by runway
    - Noise monitor closest points for 24L only
    - Layer controls to toggle each feature group
    """
    
    print("\n" + "="*80)
    print("CREANT MAPA INTERACTIU AVANÇAT")
    print("="*80)
    
    # Create base map
    m = folium.Map(
        location=[41.28, 2.08],
        zoom_start=11,
        tiles='OpenStreetMap'
    )
    
    # ===== REFERENCE POINTS =====
    reference_group = folium.FeatureGroup(name='Punts de Referència', show=True)
    
    # Airport
    folium.Marker(
        [41.2971, 2.0785],
        popup='<b>Aeroport Barcelona El Prat (LEBL)</b>',
        icon=folium.Icon(color='red', icon='plane', prefix='fa'),
        tooltip='Aeroport LEBL'
    ).add_to(reference_group)
    
    # DVOR BCN
    folium.Marker(
        [constants.DVOR_BCN_LAT, constants.DVOR_BCN_LON],
        popup='<b>DVOR BCN</b>',
        icon=folium.Icon(color='purple', icon='broadcast-tower', prefix='fa'),
        tooltip='DVOR BCN'
    ).add_to(reference_group)
    
    # Noise Monitor
    if df_noise is not None:
        monitor_lat = constants.MONITOR_LAT
        monitor_lon = constants.MONITOR_LON
        
        folium.Marker(
            [monitor_lat, monitor_lon],
            popup='<b>Monitor de Soroll</b>',
            icon=folium.Icon(color='red', icon='volume-up', prefix='fa'),
            tooltip='Monitor de Soroll'
        ).add_to(reference_group)
        
        # 1 NM radius circle
        folium.Circle(
            location=[monitor_lat, monitor_lon],
            radius=1852,  # 1 NM in meters
            color='red',
            fill=True,
            fillOpacity=0.05,
            weight=1,
            dashArray='5, 5',
            popup='Radi de 1 NM des del monitor'
        ).add_to(reference_group)
        
    # RWY 06R Threshold Square (Visual Representation)
    # Using THR_06R_SQUARE_CORNERS from constants
    sq = constants.THR_06R_SQUARE_CORNERS
    # Folium expects list of [lat, lon]
    # Order: top_left, top_right, bottom_right, bottom_left
    square_points = [
        sq['top_left'],
        sq['top_right'],
        sq['bottom_right'],
        sq['bottom_left'],
        sq['top_left'] # Close loop
    ]
    
    folium.PolyLine(
        locations=square_points,
        color='orange',
        weight=2,
        opacity=0.8,
        popup='<b>Àrea del Llindar RWY 06R</b><br>Utilitzada per a detecció de creuament',
        tooltip='Àrea THR RWY 06R'
    ).add_to(reference_group)
    
    # DVOR/DME BCN R-234 Radial Line
    # Point 1 (DVOR BCN): 41°18'25.6"N 002°06'28.1"E
    # Point 2 (Coastline): 41°16'05.4"N 002°02'00.0"E
    dvor_lat = 41 + 18/60 + 25.6/3600  # 41.307111°
    dvor_lon = 2 + 6/60 + 28.1/3600     # 2.107806°
    coast_lat = 41 + 16/60 + 5.4/3600   # 41.268167°
    coast_lon = 2 + 2/60 + 0.0/3600     # 2.033333°
    
    folium.PolyLine(
        locations=[[dvor_lat, dvor_lon], [coast_lat, coast_lon]],
        color='red',
        weight=3,
        opacity=0.8,
        popup='<b>DVOR/DME BCN R-234</b><br>Radial 234°',
        tooltip='DVOR/DME BCN R-234'
    ).add_to(reference_group)
    
    # Add marker at coastline endpoint
    folium.CircleMarker(
        location=[coast_lat, coast_lon],
        radius=5,
        color='red',
        fill=True,
        fillColor='red',
        fillOpacity=0.7,
        popup='<b>Punt de Costa R-234</b>',
        tooltip='Costa R-234'
    ).add_to(reference_group)
    
    reference_group.add_to(m)
    
    # ===== MERGE RADAR WITH PLAN TO GET RUNWAY INFO =====
    print("\n[1/5] Fusionant dades de radar amb pla de vol...")
    
    # Normalize callsign columns
    if 'Indicativo' in df_plan.columns:
        df_plan = df_plan.rename(columns={'Indicativo': 'callsign'})
    
    # Merge to get runway info
    df_radar_merged = df_radar.merge(
        df_plan[['callsign', 'PistaDesp']], 
        on='callsign', 
        how='left'
    )
    
    # ===== FILTER BY START POINT LOCATION =====
    print("\n  Filtrant vols per ubicació del punt d'inici...")
    
    # Get first point for each flight (start point)
    first_points = df_radar_merged.groupby('callsign').first().reset_index()
    
    # Check which flights have valid start points
    valid_callsigns = []
    invalid_callsigns = []
    
    for _, row in first_points.iterrows():
        callsign = row['callsign']
        lat = row['LAT']
        lon = row['LON']
        
        if point_in_quadrilateral(lat, lon, constants.VALID_START_SQUARE_CORNERS):
            valid_callsigns.append(callsign)
        else:
            invalid_callsigns.append(callsign)
    
    print(f"  Punts d'inici vàlids: {len(valid_callsigns)} vols")
    print(f"  Punts d'inici invàlids (filtrats): {len(invalid_callsigns)} vols")
    
    # Filter radar data to only include flights with valid start points
    df_radar_merged = df_radar_merged[df_radar_merged['callsign'].isin(valid_callsigns)]
    
    # Add Hour column for filtering
    try:
        # Time format is likely HH:MM:SS:fff or HH:MM:SS
        # We can safely extract the first 2 characters for the hour
        df_radar_merged['hour'] = df_radar_merged['Time'].astype(str).str.slice(0, 2).astype(int)
        print(f"  Extracted hours: {sorted(df_radar_merged['hour'].unique())}")
    except Exception as e:
        print(f"  Warning: Could not parse time for hourly filtering: {e}")
        df_radar_merged['hour'] = -1

    # Split by runway
    df_24l = df_radar_merged[df_radar_merged['PistaDesp'].str.contains('24L', na=False)]
    df_06r = df_radar_merged[df_radar_merged['PistaDesp'].str.contains('06R', na=False)]
    
    print(f"  24L flights (after filtering): {df_24l['callsign'].nunique()}")
    print(f"  06R flights (after filtering): {df_06r['callsign'].nunique()}")
    
    # ===== TRAJECTORIES =====
    print("\n[2/5] Adding trajectories...")
    
    # 24L Trajectories
    traj_24l_group = folium.FeatureGroup(name='🔵 RWY 24L - Trajectories', show=True)
    _add_trajectories(df_24l, traj_24l_group, color_base='blue')
    traj_24l_group.add_to(m)
    
    # 06R Trajectories
    traj_06r_group = folium.FeatureGroup(name='🟢 RWY 06R - Trajectories', show=True)
    _add_trajectories(df_06r, traj_06r_group, color_base='green')
    traj_06r_group.add_to(m)
    
    # ===== TURN START POINTS =====
    if df_turns is not None and not df_turns.empty:
        print("\n[3/5] Adding turn start points...")
        
        # Merge turns with plan to get runway
        df_turns_merged = df_turns.merge(
            df_plan[['callsign', 'PistaDesp']], 
            on='callsign', 
            how='left'
        )
        
        # Filter turns to only include flights with valid start points
        df_turns_merged = df_turns_merged[df_turns_merged['callsign'].isin(valid_callsigns)]
        
        # Only add 24L turn points (06R is not analyzed for turn detection)
        turns_24l = df_turns_merged[df_turns_merged['PistaDesp'].str.contains('24L', na=False)]
        
        # 24L Turn Points
        turns_24l_group = folium.FeatureGroup(name='🔵 RWY 24L - Turn Points', show=False)
        _add_turn_points(turns_24l, turns_24l_group, color='darkblue')
        turns_24l_group.add_to(m)
    
    # ===== NOISE MONITOR CLOSEST POINTS =====
    if df_noise is not None and not df_noise.empty:
        print("\n[4/5] Adding noise monitor points...")
        
        # Merge noise with plan to get runway
        df_noise_merged = df_noise.merge(
            df_plan[['callsign', 'PistaDesp']], 
            on='callsign', 
            how='left'
        )
        
        # Filter noise data to only include flights with valid start points (geographic filtering)
        df_noise_merged = df_noise_merged[df_noise_merged['callsign'].isin(valid_callsigns)]
        
        # Only add 24L noise points (06R is not analyzed for noise monitor)
        noise_24l = df_noise_merged[df_noise_merged['PistaDesp'].str.contains('24L', na=False)]
        
        # 24L Noise Points
        noise_24l_group = folium.FeatureGroup(name='🔵 RWY 24L - Noise Monitor', show=False)
        _add_noise_points(noise_24l, noise_24l_group, monitor_lat, monitor_lon, color_prefix='blue')
        noise_24l_group.add_to(m)
    
    # ===== CONTROLS AND PLUGINS =====
    print("\n[5/5] Adding controls and plugins...")
    
    # Layer Control
    folium.LayerControl(collapsed=False).add_to(m)
    
    # Mouse Position
    plugins.MousePosition().add_to(m)
    
    # Measure Control
    plugins.MeasureControl(position='topleft').add_to(m)
    
    # Fullscreen
    plugins.Fullscreen().add_to(m)
    
    # Minimap
    plugins.MiniMap(toggle_display=True).add_to(m)
    
    # Legend
    _add_legend(m)
    
    # Save map
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    m.save(output_path)
    
    print(f"\n✓ Saved interactive map to: {output_path}")
    print("="*80)


def _add_trajectories(df, feature_group, color_base='blue'):
    """Add trajectory polylines to feature group."""
    colors = {
        'blue': ['blue', 'darkblue', 'lightblue', 'cadetblue'],
        'green': ['green', 'darkgreen', 'lightgreen', 'lime']
    }
    
    color_palette = colors.get(color_base, ['blue'])
    
    for idx, (callsign, group) in enumerate(df.groupby('callsign')):
        # Sort by time
        if 'time_seconds' in group.columns:
            group = group.sort_values('time_seconds')
        elif 'Time' in group.columns:
            group = group.sort_values('Time')
        
        # Get coordinates
        lats = group['lat'].values if 'lat' in group.columns else group.get('LAT', pd.Series()).values
        lons = group['lon'].values if 'lon' in group.columns else group.get('LON', pd.Series()).values
        
        # Filter valid
        valid_mask = ~(np.isnan(lats) | np.isnan(lons))
        lats = lats[valid_mask]
        lons = lons[valid_mask]
        
        if len(lats) < 2:
            continue
        
        # Create trajectory
        points = list(zip(lats, lons))
        color = color_palette[idx % len(color_palette)]
        
        folium.PolyLine(
            points,
            color=color,
            weight=2,
            opacity=0.6,
            popup=f'<b>{callsign}</b><br>Trajectory',
            tooltip=callsign
        ).add_to(feature_group)
        
        # Start point
        folium.CircleMarker(
            location=[lats[0], lons[0]],
            radius=3,
            color=color,
            fill=True,
            fillColor=color,
            fillOpacity=0.7,
            popup=f'<b>{callsign}</b><br>Start',
            tooltip=f'{callsign} - Start'
        ).add_to(feature_group)


def _add_turn_points(df_turns, feature_group, color='blue'):
    """Add turn start point markers to feature group."""
    for _, row in df_turns.iterrows():
        if pd.notna(row.get('lat_turn')) and pd.notna(row.get('lon_turn')):
            callsign = row.get('callsign', 'Unknown')
            alt = row.get('alt_turn', 0)
            ra = row.get('ra_turn', 0)
            hdg = row.get('hdg_turn', 0)
            tta = row.get('tta_turn', 0)
            radial = row.get('radial_bcn', 0)
            method = row.get('detection_method', 'Unknown')
            
            popup_html = f"""
            <b>Turn Start: {callsign}</b><br>
            Altitude: {alt:.0f} ft<br>
            Roll Angle: {ra:.1f}°<br>
            Heading: {hdg:.1f}°<br>
            Track: {tta:.1f}°<br>
            BCN Radial: {radial:.1f}°<br>
            Method: {method}
            """
            
            folium.Marker(
                [row['lat_turn'], row['lon_turn']],
                popup=popup_html,
                icon=folium.Icon(color=color, icon='location-arrow', prefix='fa'),
                tooltip=f'{callsign} - Turn Start'
            ).add_to(feature_group)


def _add_noise_points(df_noise, feature_group, monitor_lat, monitor_lon, color_prefix='blue'):
    """Add noise monitor closest approach points to feature group."""
    
    def get_color_by_distance(dist_nm):
        if dist_nm < 0.5:
            return 'red'
        elif dist_nm < 1.0:
            return 'orange'
        elif dist_nm < 2.0:
            return 'yellow'
        else:
            return color_prefix
    
    for _, row in df_noise.iterrows():
        callsign = row['callsign']
        min_dist_nm = row['min_dist_NM']
        alt_min = row.get('alt_min_ft', 0)
        
        # Get coordinates of closest point
        if 'x_min' in row and 'y_min' in row:
            lat_min, lon_min = xy_to_latlon(row['x_min'], row['y_min'])
        else:
            continue
        
        color = get_color_by_distance(min_dist_nm)
        
        popup_html = f"""
        <b>{callsign}</b><br>
        Min Distance: {min_dist_nm:.3f} NM<br>
        Altitude: {alt_min:.0f} ft
        """
        
        # Marker at closest point
        folium.CircleMarker(
            location=[lat_min, lon_min],
            radius=6,
            color=color,
            fill=True,
            fillColor=color,
            fillOpacity=0.8,
            popup=popup_html,
            tooltip=f'{callsign} - {min_dist_nm:.3f} NM'
        ).add_to(feature_group)
        
        # Line from monitor to closest point
        folium.PolyLine(
            [[monitor_lat, monitor_lon], [lat_min, lon_min]],
            color=color,
            weight=1,
            opacity=0.3,
            dashArray='5, 5'
        ).add_to(feature_group)


def _add_legend(m):
    """Add legend to map."""
    legend_html = '''
    <div style="position: fixed; 
                bottom: 50px; left: 50px; width: 280px; 
                background-color: white; border:2px solid grey; z-index:9999; 
                font-size:13px; padding: 15px; border-radius: 5px;">
    <p style="margin: 0 0 10px 0;"><strong>📍 Interactive Map Guide</strong></p>
    
    <p style="margin: 5px 0;"><i class="fa fa-layer-group"></i> <b>Layers</b> (top right):</p>
    <p style="margin: 2px 0 2px 15px; font-size: 12px;">🔵 <b>RWY 24L</b> (Blue)</p>
    <p style="margin: 2px 0 2px 15px; font-size: 12px;">🟢 <b>RWY 06R</b> (Green)</p>
    <p style="margin: 5px 0 2px 15px; font-size: 11px; font-style: italic;">Toggle layers on/off to view:</p>
    <ul style="margin: 2px 0; padding-left: 30px; font-size: 11px;">
        <li>Trajectories (all flights)</li>
        <li>Turn Points</li>
        <li>Noise Monitor</li>
    </ul>
    
    <p style="margin: 8px 0 3px 0;"><i class="fa fa-ruler"></i> <b>Tools:</b></p>
    <p style="margin: 2px 0 2px 15px; font-size: 12px;">• Measure (top left)</p>
    <p style="margin: 2px 0 2px 15px; font-size: 12px;">• Fullscreen</p>
    
    <hr style="margin: 10px 0;">
    <p style="margin: 5px 0;"><strong>Noise Monitor Colors:</strong></p>
    <p style="margin: 2px 0; font-size: 12px;"><i class="fa fa-circle" style="color:red"></i> < 0.5 NM</p>
    <p style="margin: 2px 0; font-size: 12px;"><i class="fa fa-circle" style="color:orange"></i> 0.5 - 1.0 NM</p>
    <p style="margin: 2px 0; font-size: 12px;"><i class="fa fa-circle" style="color:yellow"></i> 1.0 - 2.0 NM</p>
    <p style="margin: 2px 0; font-size: 12px;"><i class="fa fa-circle" style="color:green"></i> > 2.0 NM</p>
    </div>
    '''
    m.get_root().html.add_child(folium.Element(legend_html))


def main(radar_path="Inputs/P3_04h_08h_with_xy.csv"):
    """Main function to generate the advanced interactive map."""
    print("="*80)
    print("ADVANCED INTERACTIVE MAP GENERATION")
    print("="*80)
    
    # Load data
    print("\nLoading data...")
    from functions.data_loader import load_and_filter_data
    
    # radar_path is passed as argument
    plan_path = "Inputs/P3_DEP_LEBL.xlsx"
    turns_path = "Outputs/turns_analysis.csv"
    noise_path = "Outputs/noise_monitor_analysis.csv"
    
    df_radar, df_plan = load_and_filter_data(radar_path, plan_path, verbose=True)
    
    # Load turns
    df_turns = None
    if os.path.exists(turns_path):
        df_turns = pd.read_csv(turns_path)
        print(f"  Loaded {len(df_turns)} turn detection results")
    
    # Load noise
    df_noise = None
    if os.path.exists(noise_path):
        df_noise = pd.read_csv(noise_path)
        print(f"  Loaded {len(df_noise)} noise monitor results")
    
    # Create map
    create_advanced_interactive_map(
        df_radar=df_radar,
        df_plan=df_plan,
        df_turns=df_turns,
        df_noise=df_noise,
        output_path="Outputs/interactive_map.html"
    )


if __name__ == "__main__":
    main()
