import pandas as pd
import sys
import os
import shutil

# Mimic main.py imports
sys.path.append(os.getcwd())
from functions.geo_utils import add_xy_to_dataframe

print("Debug Pipeline Step 1: Loading Data")

files = ["Inputs/P3_04h_08h.csv"] # Check the second file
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
    # Mocking LAT/LON checking
    if 'LAT' in df_combined.columns and 'LON' in df_combined.columns:
        df_combined = add_xy_to_dataframe(df_combined, lat_col='LAT', lon_col='LON', x_col='X', y_col='Y')
        print("X/Y calculated.")
        if 'x' in df_combined.columns: print("Lower case x found??") # Check case sensitivity
        if 'X' in df_combined.columns: print("Upper case X found.")
    
    curr_run = "Inputs/P3_current_run_debug.csv"
    print(f"Saving to {curr_run}...")
    df_combined.to_csv(curr_run, index=False, sep=';', decimal=',')
    print("Saved.")
    
    # Now try to verify what generate_starts does
    print("Simulating generate_starts loading...")
    from functions.data_loader import load_and_filter_data
    
    # We need to make sure we use the file we just saved
    # load_and_filter_data uses P3_DEP_LEBL.xlsx as plan_path
    # We need to make sure that exists
    
    print("Calling load_and_filter_data...")
    df_radar, df_plan = load_and_filter_data(radar_path=curr_run, verbose=True)
    print("load_and_filter_data success.")
    
except Exception as e:
    print(f"CRASHED: {e}")
    import traceback
    traceback.print_exc()
