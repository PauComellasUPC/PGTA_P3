import pandas as pd
import os
from functions.flight_start_detector import detect_flight_starts

def main(radar_path="Inputs/P3_04h_08h_with_xy.csv"):
    print("Starting generation of starts.csv...")
    
    # Paths
    # radar_path is passed as argument
    plan_path = "Inputs/P3_DEP_LEBL.xlsx"
    output_path = "Outputs/starts.csv"
    
    # 1. Load Data using data_loader (handles duplicates and splitting)
    print("Loading Data via data_loader...")
    from functions.data_loader import load_and_filter_data
    
    # We use verbose=False to avoid cluttering output
    df_radar, df_plan = load_and_filter_data(verbose=False)
    
    print(f"Loaded {len(df_radar)} radar records and {len(df_plan)} flight plans.")
    
    # Rename columns to match what detect_flight_starts expects
    # data_loader returns: Time, LAT, LON, H(m), callsign, x, y, ...
    col_map = {
        'LAT': 'lat', 'LON': 'lon', 'H(m)': 'h_m', 'Time': 'ToD',
        # 'callsign' is already 'callsign'
        # 'x', 'y' are already present
    }
    df_radar = df_radar.rename(columns={k: v for k, v in col_map.items() if k in df_radar.columns})
    
    # Convert h from meters to feet if needed
    if 'h_m' in df_radar.columns and 'h' not in df_radar.columns:
        df_radar['h'] = df_radar['h_m'] * 3.28084
    
    # Convert ToD to datetime
    # data_loader might have already created a 'timestamp' column?
    if 'timestamp' in df_radar.columns:
        df_radar['ToD'] = df_radar['timestamp']
    elif 'ToD' in df_radar.columns:
        # Time format is HH:MM:SS:mmm
        # If it's already datetime (from data_loader?), good.
        if not pd.api.types.is_datetime64_any_dtype(df_radar['ToD']):
             df_radar['ToD'] = pd.to_datetime('2000-01-01 ' + df_radar['ToD'].astype(str), errors='coerce')
        
    if 'ToD' in df_radar.columns:
        if df_radar['ToD'].dt.tz is None:
            df_radar['ToD'] = df_radar['ToD'].dt.tz_localize('UTC')
    
    print(f"After column mapping: {len(df_radar)} rows")
    
    # Prepare df_plan for detect_flight_starts
    # It expects 'callsign' and 'PistaDesp'
    # data_loader returns 'callsign_norm' as the unique ID? 
    # No, data_loader returns df_plan with 'callsign_norm' as the unique ID (e.g. UPS242_1)
    # And df_radar has 'callsign' matching that.
    
    if 'callsign_norm' in df_plan.columns:
        df_plan = df_plan.rename(columns={'callsign_norm': 'callsign'})
    elif 'Indicativo' in df_plan.columns:
        df_plan = df_plan.rename(columns={'Indicativo': 'callsign'})
        
    # 3. Detect Starts
    print("Detecting Flight Starts...")
    df_starts = detect_flight_starts(df_radar, df_plan)
    
    # Filter by start point location
    print("Filtering starts by location...")
    from functions.geo_utils import point_in_quadrilateral
    import constants
    
    valid_starts = []
    for idx, row in df_starts.iterrows():
        lat = row['lat']
        lon = row['lon']
        if point_in_quadrilateral(lat, lon, constants.VALID_START_SQUARE_CORNERS):
            valid_starts.append(idx)
            
    original_count = len(df_starts)
    df_starts = df_starts.loc[valid_starts]
    print(f"Filtered {original_count - len(df_starts)} starts outside valid area. Remaining: {len(df_starts)}")
    
    # 4. Save Output
    print(f"Saving {len(df_starts)} start events to {output_path}...")
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    df_starts.to_csv(output_path, index=False)
    print("Done.")

if __name__ == "__main__":
    main()
