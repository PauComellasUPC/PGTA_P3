"""
analyze_noise_monitor.py - Analyze aircraft distances to noise monitor
Proyecto 3 - PGTA
"""

import sys
import os

# Add project root to sys.path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

import constants
import pandas as pd
import numpy as np
from functions.interpolate_radar import interpolate_to_1s
from functions.noise_monitor import analyze_all_trajectories, plot_trajectory_with_sonometre
from functions.geo_utils import latlon_to_xy

def main(radar_path="Inputs/P3_04h_08h_with_xy.csv"):
    print("="*80)
    print("NOISE MONITOR DISTANCE ANALYSIS")
    print("="*80)
    
    # === CONFIGURATION ===
    # radar_path is passed as argument
    plan_path = "Inputs/P3_DEP_LEBL.xlsx"
    output_csv = "Outputs/noise_monitor_analysis.csv"
    plots_dir = "Outputs/noise_plots"
    
    # Noise monitor coordinates (example - replace with actual coordinates)
    # Using a point near LEBL as example
    MONITOR_LAT = constants.MONITOR_LAT  
    MONITOR_LON = constants.MONITOR_LON   
    
    print(f"\nNoise Monitor Location:")
    print(f"  Latitude: {MONITOR_LAT}°N")
    print(f"  Longitude: {MONITOR_LON}°E")
    
    # === STEP 1: LOAD AND FILTER DATA ===
    print("\n[1/5] Loading and filtering data (RWY 24L only)...")
    
    from functions.data_loader import load_and_filter_data
    df_radar, df_plan = load_and_filter_data(radar_path, plan_path, verbose=True)
    
    # Filter to only include RWY 24L flights (exclude 06R from noise monitor analysis)
    print("  Filtering for RWY 24L only...")
    df_plan_24l = df_plan[df_plan['PistaDesp'].str.contains('24L', na=False)].copy()
    # Use 'Indicativo' column which is the callsign column in df_plan
    valid_callsigns_24l = set(df_plan_24l['Indicativo'].unique())
    df_radar = df_radar[df_radar['callsign'].isin(valid_callsigns_24l)].copy()
    df_plan = df_plan_24l
    
    print(f"  Filtered to {len(df_plan)} flights on RWY 24L")
    print(f"  Radar records: {len(df_radar)}")
    
    # === APPLY GEOGRAPHIC FILTER ===
    print("  Applying geographic filter (start point must be within runway limits)...")
    from functions.geo_utils import point_in_quadrilateral
    
    # Get first point for each flight to check if it's within valid start area
    valid_callsigns_geo = set()
    for callsign in df_radar['callsign'].unique():
        flight_data = df_radar[df_radar['callsign'] == callsign].sort_values('Time')
        if len(flight_data) > 0:
            first_point = flight_data.iloc[0]
            lat = first_point['LAT']
            lon = first_point['LON']
            
            # Check if start point is within valid geographic boundaries
            if point_in_quadrilateral(lat, lon, constants.VALID_START_SQUARE_CORNERS):
                valid_callsigns_geo.add(callsign)
    
    # Filter to only include flights with valid start points
    df_radar = df_radar[df_radar['callsign'].isin(valid_callsigns_geo)].copy()
    df_plan = df_plan[df_plan['Indicativo'].isin(valid_callsigns_geo)].copy()
    
    print(f"  After geographic filter: {len(df_plan)} flights")
    print(f"  Radar records: {len(df_radar)}")
    
    # Prepare columns
    col_map = {
        'LAT': 'lat', 'LON': 'lon', 'H(m)': 'h_m', 'Time': 'time_str',
        'X': 'x', 'Y': 'y', 'IVV': 'ivv'
    }
    df_radar = df_radar.rename(columns={k: v for k, v in col_map.items() if k in df_radar.columns})
    
    # Force numeric types
    for col in ['lat', 'lon', 'h_m', 'x', 'y', 'ivv']:
        if col in df_radar.columns:
            df_radar[col] = pd.to_numeric(df_radar[col], errors='coerce')
    
    # Convert time
    if 'time_str' in df_radar.columns:
        df_radar['time_str'] = df_radar['time_str'].astype(str)
        df_radar = df_radar[df_radar['time_str'] != 'nan']
        df_radar['time_str'] = df_radar['time_str'].str.replace(r':(\d{3})$', r'.\1', regex=True)
        df_radar['timestamp'] = pd.to_datetime('2000-01-01 ' + df_radar['time_str'], errors='coerce')
        df_radar = df_radar.dropna(subset=['timestamp'])
        df_radar['time_seconds'] = (df_radar['timestamp'] - df_radar['timestamp'].min()).dt.total_seconds()
        
    # === RE-CALCULATE X/Y TO ENSURE CONSISTENCY ===
    # The input CSV might have X/Y from a different projection center.
    # We re-calculate them here to match the current constants.
    print("  Re-calculating X/Y coordinates from Lat/Lon...")
    if 'lat' in df_radar.columns and 'lon' in df_radar.columns:
        df_radar['x'], df_radar['y'] = latlon_to_xy(
            df_radar['lat'].values, 
            df_radar['lon'].values
        )
    
    # === STEP 2: INTERPOLATE TO 1S ===
    print("\n[2/5] Interpolating to 1s intervals...")
    df_interp = interpolate_to_1s(df_radar, callsign_col='callsign', time_col='time_seconds')
    print(f"  Interpolated data: {len(df_interp)} records")
    
    # === STEP 3: ANALYZE DISTANCES ===
    print("\n[3/5] Computing minimum distances to noise monitor...")
    
    df_results = analyze_all_trajectories(
        df_interp,
        monitor_lat=MONITOR_LAT,
        monitor_lon=MONITOR_LON,
        callsign_col='callsign'
    )
    
    if len(df_results) == 0:
        print("  No results generated.")
        return
    
    print(f"  Analyzed {len(df_results)} trajectories")
    
    # === STEP 4: SAVE OUTPUT ===
    print("\n[4/5] Saving output...")
    
    os.makedirs(os.path.dirname(output_csv), exist_ok=True)
    df_results.to_csv(output_csv, index=False)
    print(f"  Saved analysis to: {output_csv}")
    
    # Print statistics
    print(f"\nStatistics (RWY 24L only):")
    print(f"  Mean minimum distance: {df_results['min_dist_NM'].mean():.3f} NM")
    print(f"  Median minimum distance: {df_results['min_dist_NM'].median():.3f} NM")
    print(f"  Min distance: {df_results['min_dist_NM'].min():.3f} NM")
    print(f"  Max distance: {df_results['min_dist_NM'].max():.3f} NM")
    
    # Flights within certain distances
    within_1nm = (df_results['min_dist_NM'] < 1.0).sum()
    within_2nm = (df_results['min_dist_NM'] < 2.0).sum()
    print(f"  Flights within 1 NM: {within_1nm} ({within_1nm/len(df_results)*100:.1f}%)")
    print(f"  Flights within 2 NM: {within_2nm} ({within_2nm/len(df_results)*100:.1f}%)")
    
    # === STEP 5: GENERATE SAMPLE PLOTS ===
    print("\n[5/5] Generating sample trajectory plots...")
    
    os.makedirs(plots_dir, exist_ok=True)
    
    # Get monitor coordinates in projected space
    monitor_x, monitor_y = latlon_to_xy(MONITOR_LAT, MONITOR_LON)
    
    # Plot top 3 closest trajectories
    closest = df_results.nsmallest(3, 'min_dist_NM')
    
    for idx, row in closest.iterrows():
        callsign = row['callsign']
        output_path = os.path.join(plots_dir, f"trajectory_{callsign}.png")
        
        try:
            plot_trajectory_with_sonometre(
                df_interp,
                callsign,
                monitor_x,
                monitor_y,
                output_path=output_path
            )
        except Exception as e:
            print(f"  Error plotting {callsign}: {e}")
    
    print(f"  Sample plots saved to: {plots_dir}")
    
    print("\n" + "="*80)
    print("ANALYSIS COMPLETE")
    print("="*80)
    print(f"\nOutput files:")
    print(f"  - Distance analysis: {output_csv}")
    print(f"  - Sample plots: {plots_dir}")
    print()

if __name__ == "__main__":
    main()
