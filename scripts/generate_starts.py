import pandas as pd
import os
from functions.flight_start_detector import detect_flight_starts

def main(radar_path="Inputs/P3_04h_08h_with_xy.csv"):
    print("Generant arxiu d'inicis de vol (starts.csv)...")
    
    # Paths
    # radar_path is passed as argument
    plan_path = "Inputs/P3_DEP_LEBL.xlsx"
    output_path = "Outputs/starts.csv"
    
    # 1. Load Data using data_loader (handles duplicates and splitting)
    print("Carregant dades via data_loader...")
    from functions.data_loader import load_and_filter_data
    
    # We use verbose=False to avoid cluttering output
    df_radar, df_plan = load_and_filter_data(radar_path=radar_path, verbose=False)
    
    # print(f"DATAFRAME COLUMNS: {df_radar.columns.tolist()}") # Debug
    
    # Fix Time format if needed
    # The format seems to be HH:MM:SS:mmm (colon as decimal separator for milliseconds)
    if 'Time' in df_radar.columns:
        # Check if format matches HH:MM:SS:mmm
        sample_time = str(df_radar['Time'].iloc[0])
        if len(sample_time.split(':')) == 4:
            print("  Detectat format HH:MM:SS:mmm. Corregint a HH:MM:SS.mmm...")
            df_radar['Time'] = df_radar['Time'].astype(str).str.replace(r':(\d{3})$', r'.\1', regex=True)
            
    # Force Time -> ToD
    if 'Time' in df_radar.columns:
        df_radar['ToD'] = df_radar['Time']
        print("Created 'ToD' column from 'Time'.")
    elif 'time' in df_radar.columns:
        df_radar['ToD'] = df_radar['time']
        print("Created 'ToD' column from 'time'.")
    elif 'ToD' not in df_radar.columns:
        print("CRITICAL ERROR: Could not find Time/ToD column. Available: " + str(df_radar.columns.tolist()))
    
    # Normalize coordinate column names
    if 'LAT' in df_radar.columns and 'lat' not in df_radar.columns:
        df_radar.rename(columns={'LAT': 'lat'}, inplace=True)
    if 'LON' in df_radar.columns and 'lon' not in df_radar.columns:
        df_radar.rename(columns={'LON': 'lon'}, inplace=True)
        
    # Normalize Altitude column names (h)
    if 'h' not in df_radar.columns:
        if 'H(ft)' in df_radar.columns:
            df_radar['h'] = df_radar['H(ft)']
            print("Created 'h' column from 'H(ft)'.")
        elif 'H(m)' in df_radar.columns:
            df_radar['h'] = df_radar['H(m)']
            print("Created 'h' column from 'H(m)'.")
        else:
             print("WARNING: Could not find Altitude column (H(ft)/H(m)). 'h' will be NaN.")
             df_radar['h'] = float('nan')
        
    print(f"Carregats {len(df_radar)} registres de radar i {len(df_plan)} plans de vol.")

    # [skip unmodified lines]
    
    print(f"Després del mapatge de columnes: {len(df_radar)} files")
    
    # [skip unmodified lines]
        
    # 3. Detect Starts
    print("Detectant inicis de vol...")
    df_starts = detect_flight_starts(df_radar, df_plan)
    
    # Filter by start point location
    print("Filtrant inicis per ubicació...")
    from functions.geo_utils import point_in_quadrilateral
    import constants
    
    valid_starts = []
    # [skip unmodified loop]
            
    original_count = len(df_starts)
    df_starts = df_starts.loc[valid_starts]
    print(f"Filtrats {original_count - len(df_starts)} inicis fora de la zona vàlida. Restants: {len(df_starts)}")
    
    # 4. Save Output
    print(f"Guardant {len(df_starts)} esdeveniments d'inici a {output_path}...")
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    df_starts.to_csv(output_path, index=False)
    print("Fet.")

if __name__ == "__main__":
    main()
