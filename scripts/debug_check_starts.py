import sys
import os
import pandas as pd
import warnings
warnings.simplefilter(action='ignore', category=FutureWarning)

# Add project root to path
sys.path.append(os.getcwd())

from functions.flight_start_detector import detect_flight_starts
from functions.data_loader import load_and_filter_data

print("Debug: Starting verification...")

try:
    # Use a small file if possible, or P3_04h_08h.csv
    radar_file = "Inputs/P3_00h_04h.csv"
    if not os.path.exists(radar_file):
        radar_file = "Inputs/P3_04h_08h.csv"
        
    print(f"Debug: Loading {radar_file}...")
    # Mocking data loader if it's too complex or just calling it
    df_raw = pd.read_csv(radar_file, sep=';', decimal=',', nrows=1000)
    
    # Minimal prep to make it compatible with detect_flight_starts
    rename_map = {}
    if 'LAT' in df_raw.columns: rename_map['LAT'] = 'lat'
    if 'LON' in df_raw.columns: rename_map['LON'] = 'lon'
    if 'H(ft)' in df_raw.columns: rename_map['H(ft)'] = 'h'
    if 'TI' in df_raw.columns: rename_map['TI'] = 'callsign'
    df_raw.rename(columns=rename_map, inplace=True)
    
    if 'Time' in df_raw.columns:
         # Fix potential format issues
         df_raw['Time'] = df_raw['Time'].astype(str).str.replace(r':(\d{3})$', r'.\1', regex=True)
         df_raw['ToD'] = pd.to_datetime(df_raw['Time'], format='mixed', dayfirst=True, utc=True, errors='coerce')
         
    print(f"Debug: Loaded {len(df_raw)} rows.")
    
    print("Debug: Calling detect_flight_starts...")
    df_starts = detect_flight_starts(df_raw, None)
    
    print("Debug: Result DataFrame columns:", df_starts.columns.tolist())
    print(f"Debug: Result rows: {len(df_starts)}")
    
    if 'runway' in df_starts.columns:
        print("SUCCESS: 'runway' column exists.")
    elif len(df_starts) > 0:
        print("FAILURE: 'runway' column missing.")
    else:
        print("WARNING: No starts detected, cannot verify columns strictly (but usually columns should exist).")
        print("Empty DF columns:", df_starts.columns.tolist())

except Exception as e:
    print(f"CRITICAL ERROR: {e}")
    import traceback
    traceback.print_exc()
