import pandas as pd
import numpy as np
from typing import Optional, List, Dict
import constants
from functions.geo_utils import geodetic_to_stereographic, calculate_distance_2d

def detect_flight_starts(df_radar: pd.DataFrame, df_plan: Optional[pd.DataFrame] = None) -> pd.DataFrame:
    """
    Detects the start of each flight.
    Start is defined as the first detection where:
    - Distance to runway threshold >= 0.5 NM
    - Aircraft is moving away from the threshold (distance increasing)
    
    Args:
        df_radar: Radar DataFrame. Must contain 'lat', 'lon', 'h', 'ToD', 'callsign'.
                  Should preferably contain 'track_number' or 'target_address' for fallback ID.
        df_plan: Optional Flight Plan DataFrame. Used to determine runway for a callsign.
                 Must contain 'callsign' and 'PistaDesp'.
                 
    Returns:
        DataFrame with columns: 
        callsign, time_start_det, lat, lon, x, y, alt, track_number, runway_used
    """
    
    # 1. Prepare Data
    df = df_radar.copy()
    
    # Handle MultiIndex if present (callsign, ToD)
    if 'ToD' not in df.columns and 'ToD' in df.index.names:
        df = df.reset_index()
    elif 'callsign' not in df.columns and 'callsign' in df.index.names:
        df = df.reset_index()
        
    # Ensure ToD is datetime
    if not pd.api.types.is_datetime64_any_dtype(df['ToD']):
        df['ToD'] = pd.to_datetime(df['ToD'], utc=True)
        
    # Create a unique ID for grouping
    # Priority: callsign > track_number > target_address
    # But we need to handle missing callsigns.
    # If callsign is missing (NaN or empty), use TN or TA.
    
    if 'callsign' not in df.columns:
        df['callsign'] = np.nan
        
    # Normalize callsign
    df['callsign'] = df['callsign'].astype(str).str.strip().str.upper()
    df.loc[df['callsign'].isin(['NAN', 'NONE', '', 'nan']), 'callsign'] = np.nan
    
    # Create 'flight_id'
    # We will use callsign if available, else TN:xxx, else TA:xxx
    def get_id(row):
        if pd.notna(row['callsign']):
            return row['callsign']
        if 'track_number' in row and pd.notna(row['track_number']):
            return f"TN:{int(row['track_number'])}"
        if 'target_address' in row and pd.notna(row['target_address']):
            return f"TA:{row['target_address']}"
        return "UNKNOWN"
        
    # Vectorized ID creation is faster but logic is complex. 
    # Let's do a fillna approach.
    df['flight_id'] = df['callsign']
    
    if 'track_number' in df.columns:
        df['flight_id'] = df['flight_id'].fillna('TN:' + df['track_number'].astype(str))
        
    if 'target_address' in df.columns:
        df['flight_id'] = df['flight_id'].fillna('TA:' + df['target_address'].astype(str))
        
    df['flight_id'] = df['flight_id'].fillna('UNKNOWN')
    
    # 2. Prepare Runway Info
    # Map callsign -> runway from plan
    callsign_to_rwy = {}
    if df_plan is not None:
        # Ensure columns
        if 'callsign' in df_plan.columns and 'PistaDesp' in df_plan.columns:
            # Normalize
            df_plan['callsign'] = df_plan['callsign'].astype(str).str.strip().str.upper()
            df_plan['PistaDesp'] = df_plan['PistaDesp'].astype(str).str.strip().str.upper()
            callsign_to_rwy = dict(zip(df_plan['callsign'], df_plan['PistaDesp']))
            
    # Threshold coordinates
    thr_24l = (constants.THR_24L_LAT, constants.THR_24L_LON)
    thr_06r = (constants.THR_06R_LAT, constants.THR_06R_LON)
    
    # Pre-calculate stereographic coords for thresholds
    x_24l, y_24l = geodetic_to_stereographic(thr_24l[0], thr_24l[1])
    x_06r, y_06r = geodetic_to_stereographic(thr_06r[0], thr_06r[1])
    
    # 3. Process each flight
    results = []
    
    grouped = df.groupby('flight_id')
    
    for flight_id, group in grouped:
        group = group.sort_values('ToD').reset_index(drop=True)
        
        # Determine Runway
        runway = None
        # Try to get from plan if ID is a callsign
        if flight_id in callsign_to_rwy:
            runway = callsign_to_rwy[flight_id]
            
        # If not in plan or ID is not a callsign, determine by proximity
        # We check the first few points (e.g. first 5) to see which threshold is closer
        if not runway:
            # Take first valid lat/lon
            valid_pos = group.dropna(subset=['lat', 'lon'])
            if valid_pos.empty:
                continue
                
            first_lat = valid_pos.iloc[0]['lat']
            first_lon = valid_pos.iloc[0]['lon']
            
            # Simple Euclidean on coords is enough for "closest threshold" guess? 
            # Better use stereographic distance.
            try:
                x, y = geodetic_to_stereographic(first_lat, first_lon)
                dist_24l = calculate_distance_2d(x, y, x_24l, y_24l)
                dist_06r = calculate_distance_2d(x, y, x_06r, y_06r)
                
                if dist_24l < dist_06r:
                    runway = 'LEBL-24L'
                else:
                    runway = 'LEBL-06R'
            except:
                continue
                
        # Set threshold coords based on runway
        if '24L' in runway:
            thr_x, thr_y = x_24l, y_24l
        elif '06R' in runway:
            thr_x, thr_y = x_06r, y_06r
        else:
            # Fallback or skip? Let's default to 24L if unknown format but unlikely
            thr_x, thr_y = x_24l, y_24l
            
        # Calculate X, Y for all points
        # We can optimize by doing this vectorized for the whole group
        # But geodetic_to_stereographic is scalar in current util.
        # Let's iterate or assume we can vectorize if we modify util. 
        # For now, row by row or apply.
        
        # Calculate X, Y
        # Note: geodetic_to_stereographic might raise error if lat/lon out of bounds
        # We should handle that.
        
        xs = []
        ys = []
        for _, row in group.iterrows():
            try:
                x, y = geodetic_to_stereographic(row['lat'], row['lon'])
                xs.append(x)
                ys.append(y)
            except:
                xs.append(np.nan)
                ys.append(np.nan)
                
        group['x'] = xs
        group['y'] = ys
        
        # Calculate distance to threshold
        group['dist_thr'] = np.sqrt((group['x'] - thr_x)**2 + (group['y'] - thr_y)**2)
        
        # Check conditions
        # 1. Dist >= 0.5
        # 2. Moving away: dist[i] > dist[i-1]
        
        # Calculate diff
        group['dist_diff'] = group['dist_thr'].diff()
        
        # Filter
        # We want the FIRST point where dist >= 0.5 AND dist_diff > 0
        # Note: The "moving away" condition applies to the segment leading TO this point?
        # Or just that the trend is away?
        # "movent-se 'away' del thr (comprovar que la distància en temps creix)"
        # This implies at time t, dist(t) > dist(t-1).
        
        candidates = group[
            (group['dist_thr'] >= 0.5) & 
            (group['dist_diff'] > 0)
        ]
        
        if not candidates.empty:
            start_row = candidates.iloc[0]
            
            results.append({
                'callsign': flight_id, # Use the ID we constructed (Callsign or TN:...)
                'time_start_det': start_row['ToD'],
                'lat': start_row['lat'],
                'lon': start_row['lon'],
                'x': start_row['x'],
                'y': start_row['y'],
                'alt': start_row['h'],
                'track_number': start_row.get('track_number', np.nan),
                'runway_used': runway
            })
            
    return pd.DataFrame(results)
