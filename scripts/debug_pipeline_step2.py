import pandas as pd
import sys
import os
import shutil

# Mimic main.py imports
sys.path.append(os.getcwd())
from functions.geo_utils import add_xy_to_dataframe
from functions.flight_start_detector import detect_flight_starts

print("Debug Pipeline Full: Loading Data + Generate Starts Logic")

# Use BOTH files as per main.py
files = ["Inputs/P3_00h_04h.csv", "Inputs/P3_04h_08h.csv"]
dfs = []

try:
    for fname in files:
        fpath = fname
        if os.path.exists(fpath):
            print(f"Reading {fname}...")
            df = pd.read_csv(fpath, low_memory=False, sep=';', decimal=',')
            print(f"Loaded {len(df)} rows.")
            dfs.append(df)
            
    df_combined = pd.concat(dfs, ignore_index=True)
    print(f"Combined size: {len(df_combined)}")
    
    print("Calculating X/Y...")
    if 'LAT' in df_combined.columns and 'LON' in df_combined.columns:
        df_combined = add_xy_to_dataframe(df_combined, lat_col='LAT', lon_col='LON', x_col='X', y_col='Y')
    
    curr_run = "Inputs/P3_current_run_debug.csv"
    print(f"Saving to {curr_run}...")
    df_combined.to_csv(curr_run, index=False, sep=';', decimal=',')
    
    # Simulate generate_starts.py logic
    print("--- Simulating generate_starts.py ---")
    
    from functions.data_loader import load_and_filter_data
    df_radar, df_plan = load_and_filter_data(radar_path=curr_run, verbose=True)
    print(f"Loaded radar for starts: {len(df_radar)} rows")
    
    # generate_starts.py lines 22-40
    if 'Time' in df_radar.columns:
        sample_time = str(df_radar['Time'].iloc[0])
        print(f"Sample Time: {sample_time}")
        if len(sample_time.split(':')) == 4:
            print("  Detectat format HH:MM:SS:mmm. Corregint...")
            df_radar['Time'] = df_radar['Time'].astype(str).str.replace(r':(\d{3})$', r'.\1', regex=True)
            print("  Sample corrected: " + df_radar['Time'].iloc[0])
            
    if 'Time' in df_radar.columns:
        df_radar['ToD'] = df_radar['Time']

    # Normalize coordinate column names (mimic generate_starts.py)
    if 'LAT' in df_radar.columns and 'lat' not in df_radar.columns:
        df_radar.rename(columns={'LAT': 'lat'}, inplace=True)
    if 'LON' in df_radar.columns and 'lon' not in df_radar.columns:
        df_radar.rename(columns={'LON': 'lon'}, inplace=True)
        
    # Normalize Altitude column names (h)
    if 'h' not in df_radar.columns:
        if 'H(ft)' in df_radar.columns:
            df_radar['h'] = df_radar['H(ft)']
        elif 'H(m)' in df_radar.columns:
            df_radar['h'] = df_radar['H(m)']
        else:
             df_radar['h'] = float('nan')

    # Formatting checking
    if 'ToD' in df_radar.columns:
        print("Checking ToD conversion...")
        try:
             # This is what flight_start_detector does
             pd.to_datetime(df_radar['ToD'], utc=True)
             print("ToD conversion OK.")
        except Exception as e:
             print(f"ToD conversion FAILED in pre-check: {e}")
             
    print("Calling detect_flight_starts...")
    detect_flight_starts(df_radar, df_plan)
    print("detect_flight_starts success.")

except Exception as e:
    print(f"CRASHED: {e}")
    import traceback
    traceback.print_exc()
