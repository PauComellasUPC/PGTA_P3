
"""
analyze_turns.py - Analyze turn start events for RWY 24L
Proyecto 3 - PGTA
"""

import sys
import os

# Add project root to sys.path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

import pandas as pd
import numpy as np
from functions.interpolate_radar import interpolate_to_1s
from functions.turn_detector import process_turns

def main(radar_path="Inputs/P3_04h_08h_with_xy.csv"):
    print("="*80)
    print("TURN START ANALYSIS (RWY 24L ONLY)")
    print("="*80)
    
    # === CONFIGURATION ===
    # radar_path is passed as argument
    plan_path = "Inputs/P3_DEP_LEBL.xlsx"
    output_csv = "Outputs/turns_analysis.csv"
    
    # === STEP 1: LOAD AND FILTER DATA ===
    print("\n[1/4] Loading and filtering data (RWY 24L only)...")
    
    from functions.data_loader import load_and_filter_data
    df_radar, df_plan = load_and_filter_data(radar_path, plan_path, verbose=True)
    
    # Filter to only include RWY 24L flights (exclude 06R from turn analysis)
    print("  Filtering for RWY 24L only...")
    df_plan_24l = df_plan[df_plan['PistaDesp'].str.contains('24L', na=False)].copy()
    # Use 'Indicativo' column which is the callsign column in df_plan
    valid_callsigns_24l = set(df_plan_24l['Indicativo'].unique())
    df_radar = df_radar[df_radar['callsign'].isin(valid_callsigns_24l)].copy()
    df_plan = df_plan_24l
    
    print(f"  Filtered to {len(df_plan)} flights on RWY 24L")
    print(f"  Radar records: {len(df_radar)}")
    
    # Use filtered data for analysis
    df_filtered = df_radar.copy()
    df_24l = df_filtered  # Alias for compatibility with existing code
    print(f"  Using {len(df_filtered)} records for analysis")
    
    # Prepare radar data columns
    col_map = {
        'LAT': 'lat', 'LON': 'lon', 'H(m)': 'h_m', 'Time': 'time_str',
        'X': 'x', 'Y': 'y', 'IVV': 'ivv', 
        'RA': 'roll_angle', 'TTA': 'true_track_angle', 'HDG': 'heading',
        'TAR': 'track_angle_rate'
    }
    df_24l = df_24l.rename(columns={k: v for k, v in col_map.items() if k in df_24l.columns})
    
    # Force numeric types
    numeric_cols = ['lat', 'lon', 'h_m', 'x', 'y', 'ivv', 'roll_angle', 'true_track_angle', 'heading', 'track_angle_rate']
    for col in numeric_cols:
        if col in df_24l.columns:
            df_24l[col] = pd.to_numeric(df_24l[col], errors='coerce')
            
    # Convert h to feet
    if 'h_m' in df_24l.columns:
        df_24l['h'] = df_24l['h_m'] * 3.28084
        
    # Convert time
    if 'time_str' in df_24l.columns:
        # Ensure time_str is string
        df_24l['time_str'] = df_24l['time_str'].astype(str)
        # Handle potential "nan" strings
        df_24l = df_24l[df_24l['time_str'] != 'nan']
        
        # Fix format HH:MM:SS:mmm -> HH:MM:SS.mmm
        # Replace last colon with dot if it looks like milliseconds
        df_24l['time_str'] = df_24l['time_str'].str.replace(r':(\d{3})$', r'.\1', regex=True)
        
        df_24l['timestamp'] = pd.to_datetime('2000-01-01 ' + df_24l['time_str'], errors='coerce')
        
        # Drop rows with invalid time
        df_24l = df_24l.dropna(subset=['timestamp'])
        
        if len(df_24l) == 0:
            print("  ERROR: No valid timestamps found after conversion.")
            return
 
        df_24l['time_seconds'] = (df_24l['timestamp'] - df_24l['timestamp'].min()).dt.total_seconds()
        
    print(f"  Data ready for interpolation: {len(df_24l)} records")
    print(f"  Columns: {df_24l.columns.tolist()}")
    
    # === STEP 2: INTERPOLATE TO 1S ===
    print("\n[2/4] Interpolating to 1s intervals...")
    # We need to interpolate to get 1s resolution for derivative calculation
    # Note: interpolate_to_1s handles forward filling of RA/TTA/HDG
    df_interp = interpolate_to_1s(df_24l, callsign_col='callsign', time_col='time_seconds')
    print(f"  Interpolated data: {len(df_interp)} records")
    
    # === STEP 3: DETECT TURNS ===
    print("\n[3/4] Detecting turn start events...")
    
    # Load calculated starts
    starts_path = "Outputs/starts.csv"
    df_starts = None
    if os.path.exists(starts_path):
        try:
            df_starts = pd.read_csv(starts_path)
            print(f"  Loaded calculated starts: {len(df_starts)} records")
        except Exception as e:
            print(f"  Warning: Could not load {starts_path}: {e}")
            
    # process_turns now uses df_starts to apply the buffer from the calculated start
    df_turns = process_turns(df_interp, df_plan=df_plan, df_starts=df_starts)
    
    if len(df_turns) == 0:
        print("  No turns detected.")
        return
        
    print(f"  Detected turns for {len(df_turns)} flights")
    
    # Add SID info from flight plan
    df_turns = pd.merge(df_turns, df_plan[['Indicativo', 'ProcDesp']], 
                        left_on='callsign', right_on='Indicativo', how='left')
    df_turns = df_turns.rename(columns={'ProcDesp': 'SID'})
    
    # === STEP 4: SAVE OUTPUT ===
    print("\n[4/4] Saving output...")
    
    # Select and rename columns as requested
    output_cols = [
        'callsign', 'time_turn', 'lat_turn', 'lon_turn', 
        'ra_turn', 'hdg_turn', 'tta_turn', 'alt_turn', 
        'SID', 'radial_bcn', 'crosses_234', 'detection_method'
    ]
    
    # Ensure all cols exist
    final_cols = [c for c in output_cols if c in df_turns.columns]
    
    df_out = df_turns[final_cols].copy()
    
    os.makedirs(os.path.dirname(output_csv), exist_ok=True)
    df_out.to_csv(output_csv, index=False)
    print(f"  Saved analysis to: {output_csv}")
    
    # Generate KML
    from functions.kml_generator import generate_turn_starts_kml
    output_kml = "Outputs/turn_starts.kml"
    generate_turn_starts_kml(df_out, output_kml)
    
    # Statistics
    print(f"\nStatistics:")
    print(f"  Mean turn altitude: {df_out['alt_turn'].mean():.1f} ft")
    print(f"  Mean distance from BCN radial 234: {df_out['radial_bcn'].sub(234).abs().mean():.2f} deg")
    print(f"  Flights crossing radial 234 (+/- 1 deg): {df_out['crosses_234'].sum()}")
    
    # Print sample
    print("\nSample Results:")
    print(df_out.head().to_string())
    
    print("\n" + "="*80)
    print("ANALYSIS COMPLETE")
    print("="*80)
    print(f"\nOutput files:")
    print(f"  - CSV: {output_csv}")
    print(f"  - KML: {output_kml}")
    print()
    
    print("\nNOTE ON UNCERTAINTY:")
    print("The detection uses interpolated data. Original parameters like RA, TTA, and HDG")
    print("have a refresh rate of 16s (4s for some). The interpolation holds these values")
    print("constant between updates. This introduces a temporal uncertainty of up to 4-16s")
    print("in the precise determination of the turn start event.")

if __name__ == "__main__":
    main()
