"""
analyze_ias.py - Analyze IAS at specific altitudes and threshold
Proyecto 3 - PGTA
"""

import sys
import os

# Add project root to sys.path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

import pandas as pd
import numpy as np
from functions.interpolate_radar import interpolate_to_1s
from functions.ias_analysis import analyze_flight_ias

def main(radar_path="Inputs/P3_04h_08h_with_xy.csv"):
    print("="*80)
    print("IAS ANALYSIS (Altitudes & THR)")
    print("="*80)
    
    # === CONFIGURATION ===
    # radar_path is passed as argument
    plan_path = "Inputs/P3_DEP_LEBL.xlsx"
    output_csv = "Outputs/ias_analysis.csv"
    
    # === STEP 1: LOAD AND FILTER DATA ===
    print("\n[1/4] Loading and filtering data (RWY 24L and 06R)...")
    
    from functions.data_loader import load_and_filter_data
    df_radar, df_plan = load_and_filter_data(radar_path, plan_path, verbose=True)
    
    # Filter for valid callsigns (already done by loader)
    # df_radar is already filtered for 24L/06R
    
    # Prepare radar data columns
    col_map = {
        'LAT': 'lat', 'LON': 'lon', 'H(m)': 'h_m', 'Time': 'time_str',
        'X': 'x', 'Y': 'y', 'IVV': 'ivv'
    }
    df_radar = df_radar.rename(columns={k: v for k, v in col_map.items() if k in df_radar.columns})
    
    # === ENFORCE STEREOGRAPHIC PROJECTION ===
    print("\n  Enforcing Stereographic Projection (2D Distance)...")
    from functions.geo_utils import add_xy_to_dataframe
    # Note: add_xy_to_dataframe expects 'lat'/'lon' columns (which we just renamed to)
    # and outputs 'x'/'y' (default)
    df_radar = add_xy_to_dataframe(df_radar, lat_col='lat', lon_col='lon', x_col='x', y_col='y')
    print("  -> X/Y coordinates recalculated from LAT/LON.")
    
    # Force numeric types
    for col in ['lat', 'lon', 'h_m', 'x', 'y', 'ivv']:
        if col in df_radar.columns:
            df_radar[col] = pd.to_numeric(df_radar[col], errors='coerce')
            
    # Convert h to feet
    if 'h_m' in df_radar.columns:
        df_radar['h'] = df_radar['h_m'] * 3.28084
        
    # Convert time
    if 'time_str' in df_radar.columns:
        df_radar['time_str'] = df_radar['time_str'].astype(str)
        df_radar = df_radar[df_radar['time_str'] != 'nan']
        # Fix format HH:MM:SS:mmm -> HH:MM:SS.mmm
        df_radar['time_str'] = df_radar['time_str'].str.replace(r':(\d{3})$', r'.\1', regex=True)
        df_radar['timestamp'] = pd.to_datetime('2000-01-01 ' + df_radar['time_str'], errors='coerce')
        df_radar = df_radar.dropna(subset=['timestamp'])
        df_radar['time_seconds'] = (df_radar['timestamp'] - df_radar['timestamp'].min()).dt.total_seconds()
        
    # Calculate GS if not present (using X, Y derivatives)
    # We'll do this AFTER interpolation for better smoothness, or before?
    # Doing it after interpolation is easier.
    
    # === STEP 2: INTERPOLATE TO 1S ===
    print("\n[2/4] Interpolating to 1s intervals...")
    df_interp = interpolate_to_1s(df_radar, callsign_col='callsign', time_col='time_seconds')
    print(f"  Interpolated data: {len(df_interp)} records")
    
    # Calculate GS (Ground Speed) in knots
    # dx/dt and dy/dt. X, Y are in NM? No, likely stereographic projection units.
    # If X, Y are in NM, speed is in knots.
    # Let's check constants or assume NM.
    # In geo_utils.py: latlon_to_xy returns NM.
    # So derivatives are NM/s. * 3600 = Knots.
    
    # We need to sort by callsign and time
    df_interp = df_interp.sort_values(['callsign', 'time_seconds'])
    
    # Calculate speed
    # We can use diff() since it's 1s interpolated
    df_interp['dx'] = df_interp.groupby('callsign')['x'].diff()
    df_interp['dy'] = df_interp.groupby('callsign')['y'].diff()
    df_interp['dt'] = df_interp.groupby('callsign')['time_seconds'].diff()
    
    # Avoid division by zero
    df_interp['gs'] = np.sqrt(df_interp['dx']**2 + df_interp['dy']**2) / df_interp['dt'] * 3600
    
    # Fill NaN (first row) with next value
    df_interp['gs'] = df_interp.groupby('callsign')['gs'].bfill()
    
    # Rename 'gs' to 'ias' as requested by user prompt "IAS850ft"
    # Note: Radar gives GS. IAS requires wind correction. 
    # Without wind data, we assume GS ~ IAS (calm wind) or just report GS labeled as requested.
    # We will use GS but label columns as requested.
    df_interp['ias'] = df_interp['gs']
    
    # === STEP 3: ANALYZE FLIGHTS ===
    print("\n[3/4] Analyzing flights...")
    
    # Load starts data if available
    starts_path = "Outputs/starts.csv"
    start_times = {}
    if os.path.exists(starts_path):
        try:
            df_starts = pd.read_csv(starts_path)
            if 'time_start_det' in df_starts.columns:
                # Ensure datetime
                df_starts['time_start_det'] = pd.to_datetime(df_starts['time_start_det'], utc=True)
                for _, row in df_starts.iterrows():
                    start_times[row['callsign']] = row['time_start_det']
            print(f"  Loaded starts data: {len(df_starts)} records")
        except Exception as e:
            print(f"  Warning: Could not load starts.csv: {e}")

    results = []
    
    for callsign, group in df_interp.groupby('callsign'):
        # Get flight plan info
        plan_row = df_plan[df_plan['Indicativo'] == callsign]
        if len(plan_row) == 0:
            continue
            
        runway = plan_row.iloc[0]['PistaDesp']
        sid = plan_row.iloc[0]['ProcDesp']
        
        # Determine time_despegue (ATOT)
        # Use ATOT from flight plan as strict operational condition
        time_despegue = None
        if 'ATOT' in plan_row.columns:
            atot_val = plan_row.iloc[0]['ATOT']
            # Parse ATOT (could be string or timedelta)
            try:
                if pd.notna(atot_val):
                    # Normalized ATOT to Timestamp (combining with date if needed, or just time)
                    # Radar timestamps are in 'timestamp' column (2000-01-01 + time)
                    # ATOT is usually just time or timedelta.
                    # We need to constructing a comparable timestamp.
                    
                    # Assuming radar "timestamp" is on "2000-01-01" + time
                    base_date = pd.Timestamp('2000-01-01')
                    
                    if hasattr(atot_val, 'total_seconds'):
                        time_despegue = base_date + atot_val
                    else:
                        # String parsing
                         val_str = str(atot_val).strip()
                         # Fix potential HH:MM:SS:mmm format
                         val_str = val_str.replace(':', '.', 1) if val_str.count(':') == 3 else val_str
                         # We might need robust parsing here. 
                         # Let's try to convert to timedelta then add to base
                         td = pd.to_timedelta(val_str)
                         time_despegue = base_date + td
                         
                    # Ensure UTC if needed (df_radar is likely naive or UTC?)
                    # Script sets: df_radar['timestamp'] = pd.to_datetime('2000-01-01 ' + ... errors='coerce')
                    # So it's naive usually unless localized later.
                    
            except Exception as e:
                # Fallback or error?
                pass
        
        # Fallback to starts.csv if ATOT missing (though strict condition implies we should depend on ATOT)
        if time_despegue is None:
            time_despegue = start_times.get(callsign)
            
        if time_despegue is None:
             # Last resort: Min timestamp (potentially unsafe)
            time_despegue = group['timestamp'].min()
            
        # Ensure timezones match (group['timestamp'] is naive derived from string, see line 58)
        # But wait, line 110 loads starts.csv as UTC?
        # Let's ensure time_despegue is naive if group is naive
        if group['timestamp'].dt.tz is None and getattr(time_despegue, 'tzinfo', None) is not None:
             time_despegue = time_despegue.tz_localize(None)
        
        # Analyze
        res = analyze_flight_ias(group, runway, time_despegue=time_despegue)
        
        if not res.empty:
            res['callsign'] = callsign
            res['time_despegue'] = time_despegue
            res['SID'] = sid
            res['runway'] = runway
            results.append(res)
            
    if not results:
        print("  No results generated.")
        return
        
    df_results = pd.DataFrame(results)
    
    # === STEP 4: SAVE OUTPUT ===
    print("\n[4/4] Saving output...")
    
    # Columns requested: callsign, time_despegue, SID, runway, IAS850ft/time/alt, IAS1500ft..., IAS3500ft..., IAS_THR/alt_THR/time, pasa_thr
    
    cols = [
        'callsign', 'time_despegue', 'SID', 'runway',
        'ias_850', 'time_850', 'alt_850',
        'ias_1500', 'time_1500', 'alt_1500',
        'ias_3500', 'time_3500', 'alt_3500',
        'ias_thr', 'alt_thr_ft', 'time_thr', 'pasa_thr', 'dist_thr_nm'
    ]
    
    # Rename columns in dataframe to match requested output
    df_results = df_results.rename(columns={'alt_thr': 'alt_thr_ft'})
    
    # Filter cols that exist
    final_cols = [c for c in cols if c in df_results.columns]
    
    df_out = df_results[final_cols].copy()
    
    os.makedirs(os.path.dirname(output_csv), exist_ok=True)
    df_out.to_csv(output_csv, index=False)
    print(f"  Saved IAS analysis to: {output_csv}")
    
    # Calculate stats
    total = len(df_out)
    missed_thr = len(df_out[~df_out['pasa_thr']]) if 'pasa_thr' in df_out.columns else 0
    
    print(f"\nStats:")
    print(f"  Total flights analyzed: {total}")
    print(f"  Flights not passing THR (< 0.05 NM): {missed_thr} ({missed_thr/total*100:.1f}%)")
    
    print("\nNOTE ON PRECISION:")
    print("Values are interpolated from 1s resampled radar data.")
    print("Original radar update rate is 4s/16s.")
    print("IAS is approximated by Ground Speed (GS) as wind data is unavailable.")

if __name__ == "__main__":
    main()
