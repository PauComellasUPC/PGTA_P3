"""
ias_analysis.py - Analyze IAS at specific altitudes and threshold
Proyecto 3 - PGTA
"""

import pandas as pd
import numpy as np
import constants
from functions.geo_utils import calculate_bearing, latlon_to_xy, point_in_quadrilateral, geodetic_to_stereographic


# Pre-calculate projected corners to avoid repeated conversion
THR_24L_SQUARE_XY = {
    k: geodetic_to_stereographic(*v) for k, v in constants.THR_24L_SQUARE_CORNERS.items()
}

THR_06R_SQUARE_XY = {
    k: geodetic_to_stereographic(*v) for k, v in constants.THR_06R_SQUARE_CORNERS.items()
}

def is_within_24l_square(lat, lon):
    """
    Check if a point (lat, lon) is within the 24L threshold square area.
    Uses point-in-polygon check in STEREOGRAPHIC PROJECTION (X/Y).
    
    Args:
        lat: Latitude in decimal degrees
        lon: Longitude in decimal degrees
        
    Returns:
        bool: True if point is within the square area
    """
    if pd.isna(lat) or pd.isna(lon) or not (-90 <= lat <= 90):
        return False
        
    x, y = geodetic_to_stereographic(lat, lon)
    return point_in_quadrilateral(x, y, THR_24L_SQUARE_XY)


def is_within_06r_square(lat, lon):
    """
    Check if a point (lat, lon) is within the 06R threshold square area.
    Uses point-in-polygon check in STEREOGRAPHIC PROJECTION (X/Y).
    
    Args:
        lat: Latitude in decimal degrees
        lon: Longitude in decimal degrees
        
    Returns:
        bool: True if point is within the square area
    """
    if pd.isna(lat) or pd.isna(lon) or not (-90 <= lat <= 90):
        return False

    x, y = geodetic_to_stereographic(lat, lon)
    return point_in_quadrilateral(x, y, THR_06R_SQUARE_XY)



def interpolate_at_altitude(df: pd.DataFrame, target_alt_ft: float) -> pd.Series:
    """
    Finds the exact moment when the aircraft crosses a target altitude.
    Uses linear interpolation between the two closest points.
    """
    # Ensure sorted by time and reset index for iloc access
    df = df.sort_values('time_seconds').reset_index(drop=True)
    
    # Find crossing point
    # Assuming climb phase for departures
    # Find indices where alt <= target and next alt > target
    below = df['h'] <= target_alt_ft
    above = df['h'] > target_alt_ft
    
    # Shift above to align with below
    crossing_mask = below & above.shift(-1).fillna(False)
    
    if not crossing_mask.any():
        return pd.Series(dtype=float)
        
    # Take the first crossing
    idx = crossing_mask.idxmax()
    
    row1 = df.iloc[idx]
    row2 = df.iloc[idx+1]
    
    alt1 = row1['h']
    alt2 = row2['h']
    
    if alt2 == alt1:
        return pd.Series(dtype=float)
        
    # Fraction of progress from alt1 to alt2
    frac = (target_alt_ft - alt1) / (alt2 - alt1)
    
    # Interpolate values
    result = pd.Series({
        f'alt_{int(target_alt_ft)}': target_alt_ft,
        f'time_{int(target_alt_ft)}': row1['timestamp'] + (row2['timestamp'] - row1['timestamp']) * frac,
        f'ias_{int(target_alt_ft)}': np.nan  # Initialize as NaN, will be filled if speed col exists
    })
    
    # Determine speed column
    speed_col = None
    if 'ias' in df.columns:
        speed_col = 'ias'
    elif 'gs' in df.columns:
        speed_col = 'gs'
    elif 'speed' in df.columns:
        speed_col = 'speed'
        
    if speed_col:
        val1 = row1[speed_col]
        val2 = row2[speed_col]
        result[f'ias_{int(target_alt_ft)}'] = val1 + (val2 - val1) * frac
    else:
        result[f'ias_{int(target_alt_ft)}'] = np.nan
        
    return result


def get_ias_at_thr(df: pd.DataFrame, thr_lat: float, thr_lon: float, 
                   method: str = 'A', radius_nm: float = 0.1,
                   use_square_area: bool = False,
                   threshold_type: str = '24L') -> pd.Series:
    """
    Get IAS and altitude at threshold crossing.
    
    Args:
        df: DataFrame with trajectory data (must have x, y, h, timestamp columns)
        thr_lat: Threshold latitude
        thr_lon: Threshold longitude
        method: 'A' for closest point on segment, 'B' for radius average
        radius_nm: Radius for method B (NM)
        use_square_area: If True, use square area detection
        threshold_type: '24L' or '06R' - determines which square area to use
        
    Returns:
        Series with ias_thr, alt_thr, time_thr, pasa_thr, dist_thr_nm
    """
    
    if len(df) < 2:
        return pd.Series({
            'ias_thr': np.nan,
            'alt_thr': np.nan,
            'time_thr': pd.NaT,
            'pasa_thr': False,
            'dist_thr_nm': np.nan
        })
    
    # If using square area detection
    if use_square_area:
        # Select appropriate square check function based on threshold type
        if threshold_type == '24L':
            check_function = is_within_24l_square
        elif threshold_type == '06R':
            check_function = is_within_06r_square
        else:
            # Unknown threshold type, fall back to distance method
            use_square_area = False
        
        if use_square_area:
            # Check which points are within the square area
            # Prefer using 'x'/'y' columns directly (Stereographic 2D) as requested by user
            # "Everything must be in 2D" and "route analysed... must be in the stereographic projection"
            if 'x' in df.columns and 'y' in df.columns:
                 # Helper to check point in quad using X/Y directly
                 def is_in_quad_xy(px, py, quad_corners_xy):
                     return point_in_quadrilateral(px, py, quad_corners_xy)
                 
                 target_quad = THR_24L_SQUARE_XY if threshold_type == '24L' else THR_06R_SQUARE_XY
                 within_square = df.apply(lambda row: is_in_quad_xy(row['x'], row['y'], target_quad), axis=1)
                 # print(f"  DEBUG: Using 'x'/'y' columns (2D), found {within_square.sum()} points in square")
                 
            elif 'lat' in df.columns and 'lon' in df.columns:
                within_square = df.apply(lambda row: check_function(row['lat'], row['lon']), axis=1)
                # print(f"  DEBUG: Using 'lat'/'lon' columns, found {within_square.sum()} points in square")
            elif 'LAT' in df.columns and 'LON' in df.columns:
                within_square = df.apply(lambda row: check_function(row['LAT'], row['LON']), axis=1)
                # print(f"  DEBUG: Using 'LAT'/'LON' columns, found {within_square.sum()} points in square")
            else:
                # No lat/lon columns, fall back to distance method
                # print(f"  DEBUG: No xy/lat/lon columns found in df. Columns: {df.columns.tolist()}")
                use_square_area = False
            
            if use_square_area and within_square.any():
                # Get all points within the square
                df_in_square = df[within_square].copy()
                
                # Take the first point entering the square
                first_point = df_in_square.iloc[0]
                
                # print(f"  DEBUG: First point in square - h={first_point.get('h', 'N/A')}, timestamp={first_point.get('timestamp', 'N/A')}")
                
                # Determine speed column
                speed_col = None
                if 'ias' in df.columns: 
                    speed_col = 'ias'
                elif 'gs' in df.columns: 
                    speed_col = 'gs'
                
                result = pd.Series({
                    'ias_thr': first_point.get(speed_col, np.nan) if speed_col else np.nan,
                    'alt_thr': first_point.get('h', np.nan),
                    'time_thr': first_point.get('timestamp', pd.NaT),
                    'pasa_thr': True,
                    'dist_thr_nm': 0.0  # Within square, so distance is effectively 0
                })
                
                return result
    
    # Original distance-based method
    # Calculate distance to THR for all points
    # Assuming df has 'x' and 'y' from stereographic projection
    thr_x, thr_y = latlon_to_xy(thr_lat, thr_lon)
    
    dists = np.sqrt((df['x'] - thr_x)**2 + (df['y'] - thr_y)**2)
    min_dist_nm = dists.min()
    
    result = pd.Series({
        'ias_thr': np.nan,
        'alt_thr': np.nan,
        'time_thr': pd.NaT,
        'pasa_thr': False,
        'dist_thr_nm': min_dist_nm
    })
    
    # Determine speed column
    speed_col = None
    if 'ias' in df.columns: 
        speed_col = 'ias'
    elif 'gs' in df.columns: 
        speed_col = 'gs'
    
    if method == 'A':
        # Find segment closest to THR
        idx_min = dists.idxmin()
        # Check neighbors
        candidates = []
        if idx_min > 0: 
            candidates.append((idx_min-1, idx_min))
        if idx_min < len(df)-1: 
            candidates.append((idx_min, idx_min+1))
        
        best_dist = float('inf')
        best_interp = None
        
        for i1, i2 in candidates:
            p1 = df.iloc[i1]
            p2 = df.iloc[i2]
            
            x1, y1 = p1['x'], p1['y']
            x2, y2 = p2['x'], p2['y']
            
            dx = x2 - x1
            dy = y2 - y1
            
            if dx == 0 and dy == 0:
                continue
                
            # Project THR onto line segment
            t = ((thr_x - x1) * dx + (thr_y - y1) * dy) / (dx*dx + dy*dy)
            
            # Clamp t to segment [0, 1]
            t_clamped = max(0, min(1, t))
            
            # Point on segment
            px = x1 + t_clamped * dx
            py = y1 + t_clamped * dy
            
            dist = np.sqrt((px - thr_x)**2 + (py - thr_y)**2)
            
            if dist < best_dist:
                best_dist = dist
                # Interpolate values
                ts = p1['timestamp'] + (p2['timestamp'] - p1['timestamp']) * t_clamped
                alt = p1['h'] + (p2['h'] - p1['h']) * t_clamped
                speed = np.nan
                if speed_col:
                    speed = p1[speed_col] + (p2[speed_col] - p1[speed_col]) * t_clamped
                    
                best_interp = (speed, alt, ts, dist)
        
        if best_interp:
            result['ias_thr'] = best_interp[0]
            result['alt_thr'] = best_interp[1]
            result['time_thr'] = best_interp[2]
            result['dist_thr_nm'] = best_interp[3]
            # Define "pasa_thr" as passing very close, e.g. < 100m (~0.05 NM)
            # If use_square_area was attempted and failed (we are here), then it did NOT pass strictly.
            # So only allow distance-based pass if use_square_area is False.
            result['pasa_thr'] = (best_interp[3] < 0.05) if not use_square_area else False
            
    elif method == 'B':
        # Filter by radius
        mask = dists < radius_nm
        subset = df[mask]
        
        if len(subset) > 0:
            result['alt_thr'] = subset['h'].mean()
            result['time_thr'] = df.loc[dists.idxmin(), 'timestamp']
            
            if speed_col:
                result['ias_thr'] = subset[speed_col].mean()
                
            result['pasa_thr'] = True
            
    return result


def analyze_flight_ias(df_flight: pd.DataFrame, runway: str, time_despegue: pd.Timestamp = None) -> pd.Series:
    """
    Analyze IAS for a single flight.
    """
    # print(f"  DEBUG: analyze_flight_ias called for runway={runway}, df_flight shape={df_flight.shape}")
    try:
        # Filter by time_despegue if provided (to avoid taxi data affecting THR calc)
        if time_despegue is not None and pd.notna(time_despegue):
            # print(f"  DEBUG: time_despegue={time_despegue}, df_flight timestamp range: {df_flight['timestamp'].min()} to {df_flight['timestamp'].max()}")
            
            # Ensure timezones match
            if df_flight['timestamp'].dt.tz is None and time_despegue.tzinfo is not None:
                df_flight = df_flight.copy()
                df_flight['timestamp'] = df_flight['timestamp'].dt.tz_localize('UTC')
            elif df_flight['timestamp'].dt.tz is not None and time_despegue.tzinfo is None:
                time_despegue = time_despegue.tz_localize('UTC')
                
            df_filtered = df_flight[df_flight['timestamp'] >= time_despegue]
            
            if len(df_filtered) < 2:
                # print(f"  WARNING: ATOT filter removed all/most data for {runway}. Reverting to full flight data (Possible Time Mismatch).")
                # Fallback to full data to ensure we capture the flight if ATOT is wrong
                # We assume the input df_flight already represents the relevant flight segment.
                df_filtered = df_flight
            
            df_flight = df_filtered
            # print(f"  DEBUG: After time filter/fallback, df_flight shape={df_flight.shape}")
            
        if len(df_flight) < 2:
            # print(f"  DEBUG: Skipping - not enough data points ({len(df_flight)})")
            return pd.Series()

        # Determine THR coordinates based on runway
        # NOTE: We use the OPPOSITE threshold (Departure End) as the target
        # because the aircraft flies OVER the end of the runway.
        thr_lat, thr_lon = None, None
        if '24L' in str(runway):
            # Departure 24L -> Flies towards 06R
            thr_lat, thr_lon = constants.THR_06R_LAT, constants.THR_06R_LON
        elif '06R' in str(runway):
            # Departure 06R -> Flies towards 24L
            thr_lat, thr_lon = constants.THR_24L_LAT, constants.THR_24L_LON
        else:
            # Unknown runway
            return pd.Series()
            
        # 1. Altitudes
        res_850 = interpolate_at_altitude(df_flight, 850)
        res_1500 = interpolate_at_altitude(df_flight, 1500)
        res_3500 = interpolate_at_altitude(df_flight, 3500)
        
        # 2. THR (Method A)
        # Use square area detection for both runways:
        # - 06R departures cross 24L threshold -> use 24L square
        # - 24L departures cross 06R threshold -> use 06R square
        if '06R' in str(runway):
            use_square = True
            threshold_type = '24L'  # 06R departures cross 24L threshold
        elif '24L' in str(runway):
            use_square = True
            threshold_type = '06R'  # 24L departures cross 06R threshold
        else:
            use_square = False
            threshold_type = '24L'  # Default
            
        res_thr = get_ias_at_thr(df_flight, thr_lat, thr_lon, method='A', 
                                 use_square_area=use_square, threshold_type=threshold_type)
        
        # Combine
        combined = pd.concat([res_850, res_1500, res_3500, res_thr])
        return combined
    except Exception as e:
        print(f"ERROR analitzant vol (Pista: {runway}): {e}")
        import traceback
        traceback.print_exc()
        return pd.Series()
