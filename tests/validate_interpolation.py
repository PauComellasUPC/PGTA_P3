"""
validate_interpolation.py - Compare interpolated vs actual radar positions
Proyecto 3 - PGTA
"""

import sys
import os

# Add project root to sys.path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

import pandas as pd
import numpy as np
from functions.interpolate_radar import interpolate_to_1s

def validate_interpolation(df_original: pd.DataFrame, 
                          df_interpolated: pd.DataFrame,
                          callsign_col: str = 'callsign',
                          time_col: str = 'time_seconds') -> pd.DataFrame:
    """
    Compare interpolated positions against actual measurements.
    
    Args:
        df_original: Original radar data with actual measurements
        df_interpolated: Interpolated 1s data
        callsign_col: Callsign column name
        time_col: Time column name (numeric, in seconds)
        
    Returns:
        DataFrame with error statistics
    """
    
    errors = []
    
    # For each callsign
    for callsign in df_original[callsign_col].unique():
        orig = df_original[df_original[callsign_col] == callsign].copy()
        interp = df_interpolated[df_interpolated[callsign_col] == callsign].copy()
        
        if len(orig) == 0 or len(interp) == 0:
            continue
            
        # Find matching timestamps (where we have both actual and interpolated)
        # Merge on time (rounded to nearest second)
        orig['time_rounded'] = orig[time_col].round(0)
        interp['time_rounded'] = interp[time_col].round(0)
        
        merged = pd.merge(orig, interp, 
                         on=['time_rounded', callsign_col],
                         suffixes=('_actual', '_interp'))
        
        if len(merged) == 0:
            continue
            
        # Calculate position errors (x, y)
        if 'x_actual' in merged.columns and 'x_interp' in merged.columns:
            merged['pos_error_nm'] = np.sqrt(
                (merged['x_actual'] - merged['x_interp'])**2 + 
                (merged['y_actual'] - merged['y_interp'])**2
            )
        else:
            merged['pos_error_nm'] = np.nan
            
        # Calculate altitude errors
        alt_col_actual = 'h_actual' if 'h_actual' in merged.columns else 'alt_actual'
        alt_col_interp = 'h_interp' if 'h_interp' in merged.columns else 'alt_interp'
        
        if alt_col_actual in merged.columns and alt_col_interp in merged.columns:
            merged['alt_error_ft'] = np.abs(merged[alt_col_actual] - merged[alt_col_interp])
        else:
            merged['alt_error_ft'] = np.nan
            
        # Store errors
        errors.append({
            'callsign': callsign,
            'n_points': len(merged),
            'pos_error_mean_nm': merged['pos_error_nm'].mean(),
            'pos_error_max_nm': merged['pos_error_nm'].max(),
            'pos_error_std_nm': merged['pos_error_nm'].std(),
            'alt_error_mean_ft': merged['alt_error_ft'].mean(),
            'alt_error_max_ft': merged['alt_error_ft'].max(),
            'alt_error_std_ft': merged['alt_error_ft'].std(),
        })
    
    return pd.DataFrame(errors)

def main():
    """
    Main validation script - loads data, interpolates, and compares.
    """
    print("Loading radar data...")
    
    # Load sample radar data
    # Using the CSV with xy coordinates
    df = pd.read_csv("Inputs/P3_04h_08h_with_xy.csv")
    
    print(f"Loaded {len(df)} radar records")
    
    # Prepare data
    col_map = {
        'LAT': 'lat', 'LON': 'lon', 'H(m)': 'h_m', 'Time': 'time_str',
        'TI': 'callsign', 'TN': 'track_number', 'X': 'x', 'Y': 'y',
        'IVV': 'ivv', 'IAS': 'ias', 'HDG': 'hdg', 'RA': 'roll_angle',
        'TTA': 'true_track_angle', 'GS': 'ground_speed', 'TAR': 'track_angle_rate'
    }
    df = df.rename(columns={k: v for k, v in col_map.items() if k in df.columns})
    
    # Convert h from meters to feet
    if 'h_m' in df.columns:
        df['h'] = df['h_m'] * 3.28084
        
    # Convert time to seconds
    if 'time_str' in df.columns:
        df['timestamp'] = pd.to_datetime('2000-01-01 ' + df['time_str'].astype(str), errors='coerce')
        df['time_seconds'] = (df['timestamp'] - df['timestamp'].min()).dt.total_seconds()
    
    # Normalize callsign
    if 'callsign' in df.columns:
        df['callsign'] = df['callsign'].astype(str).str.strip().str.upper()
        df = df[df['callsign'] != 'NAN']
        
    # Take a sample for testing (first 5 callsigns)
    sample_callsigns = df['callsign'].unique()[:5]
    df_sample = df[df['callsign'].isin(sample_callsigns)].copy()
    
    print(f"\\nUsing sample of {len(df_sample)} records from {len(sample_callsigns)} flights")
    
    # Interpolate to 1s
    print("\\nInterpolating to 1s intervals...")
    df_interp = interpolate_to_1s(df_sample, callsign_col='callsign', time_col='time_seconds')
    
    print(f"Interpolated data: {len(df_interp)} records")
    
    # Validate
    print("\\nValidating interpolation accuracy...")
    errors = validate_interpolation(df_sample, df_interp, 
                                    callsign_col='callsign', 
                                    time_col='time_seconds')
    
    # Display results
    print("\\n" + "="*80)
    print("INTERPOLATION ERROR STATISTICS")
    print("="*80)
    
    if len(errors) > 0:
        print(f"\\nAnalyzed {len(errors)} flights:")
        print(errors.to_string(index=False))
        
        print("\\n" + "-"*80)
        print("OVERALL STATISTICS:")
        print(f"  Position Error (NM):")
        print(f"    Mean: {errors['pos_error_mean_nm'].mean():.4f}")
        print(f"    Max:  {errors['pos_error_max_nm'].max():.4f}")
        print(f"    Std:  {errors['pos_error_std_nm'].mean():.4f}")
        
        print(f"\\n  Altitude Error (ft):")
        print(f"    Mean: {errors['alt_error_mean_ft'].mean():.2f}")
        print(f"    Max:  {errors['alt_error_max_ft'].max():.2f}")
        print(f"    Std:  {errors['alt_error_std_ft'].mean():.2f}")
    else:
        print("No matching points found for validation")
    
    print("\\nDone.")

if __name__ == "__main__":
    main()
