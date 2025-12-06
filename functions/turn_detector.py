"""
turn_detector.py - Detect turn start events for RWY 24L departures
Proyecto 3 - PGTA
"""

import pandas as pd
import numpy as np
import constants
from functions.geo_utils import calculate_bearing

# Constants
RA_THRESHOLD = 3.0          # degrees
TAR_THRESHOLD = 0.5         # degrees/second (fallback)
HDG_THRESHOLD = 0.5         # degrees/second (fallback)
RADIAL_TARGET = 234.0       # degrees
RADIAL_TOLERANCE = 1.0      # degrees
CONSISTENCY_WINDOW = 3      # seconds

def calculate_derivative(series, dt=1.0):
    """Calculate derivative of a series respecting angular wrap-around for degrees."""
    diff = series.diff()
    # Handle wrap-around for angles (e.g. 359 -> 1 is +2, not -358)
    diff = (diff + 180) % 360 - 180
    return diff / dt

def detect_turn_start(df_flight: pd.DataFrame) -> pd.Series:
    """
    Detect turn start for a single flight.
    
    Logic:
    1. Prefer RA > RA_THRESHOLD (consistent for CONSISTENCY_WINDOW seconds)
    2. Fallback: TTA derivative > TAR_THRESHOLD
    3. Fallback: Heading derivative > HDG_THRESHOLD
    """
    # Sort by time
    df = df_flight.sort_values('time_seconds').reset_index(drop=True)
    
    if len(df) < CONSISTENCY_WINDOW + 1:
        return None
        
    # 1. Check RA (Roll Angle)
    if 'roll_angle' in df.columns or 'ra' in df.columns:
        ra_col = 'roll_angle' if 'roll_angle' in df.columns else 'ra'
        # Check for consistent RA > Threshold
        # We use rolling min to ensure all values in window are above threshold
        ra_mask = df[ra_col].abs() > RA_THRESHOLD
        consistent_ra = ra_mask.rolling(window=CONSISTENCY_WINDOW).min() == 1
        
        if consistent_ra.any():
            # Find first index where consistency condition is met
            # The start of the turn is CONSISTENCY_WINDOW samples back
            idx_trigger = consistent_ra.idxmax()
            idx_start = max(0, idx_trigger - CONSISTENCY_WINDOW + 1)
            return _build_result(df.iloc[idx_start], "RA")

    # 2. Fallback: TTA (True Track Angle) derivative
    if 'true_track_angle' in df.columns or 'tta' in df.columns:
        tta_col = 'true_track_angle' if 'true_track_angle' in df.columns else 'tta'
        # Calculate derivative
        tta_deriv = calculate_derivative(df[tta_col]).abs()
        
        # Check threshold
        tta_mask = tta_deriv > TAR_THRESHOLD
        consistent_tta = tta_mask.rolling(window=CONSISTENCY_WINDOW).min() == 1
        
        if consistent_tta.any():
            idx_trigger = consistent_tta.idxmax()
            idx_start = max(0, idx_trigger - CONSISTENCY_WINDOW + 1)
            return _build_result(df.iloc[idx_start], "TTA_Deriv")
            
    # 3. Fallback: Heading derivative
    if 'heading' in df.columns or 'hdg' in df.columns:
        hdg_col = 'heading' if 'heading' in df.columns else 'hdg'
        hdg_deriv = calculate_derivative(df[hdg_col]).abs()
        
        hdg_mask = hdg_deriv > HDG_THRESHOLD
        consistent_hdg = hdg_mask.rolling(window=CONSISTENCY_WINDOW).min() == 1
        
        if consistent_hdg.any():
            idx_trigger = consistent_hdg.idxmax()
            idx_start = max(0, idx_trigger - CONSISTENCY_WINDOW + 1)
            return _build_result(df.iloc[idx_start], "HDG_Deriv")
            
    return None

def _build_result(row, method):
    """Build result series with required columns."""
    # Calculate radial from BCN
    lat = row.get('lat', np.nan)
    lon = row.get('lon', np.nan)
    
    radial_bcn = np.nan
    crosses_234 = False
    
    if pd.notna(lat) and pd.notna(lon):
        radial_bcn = calculate_bearing(constants.DVOR_BCN_LAT, constants.DVOR_BCN_LON, lat, lon)
        # Check if crosses 234 +/- 1 deg
        # Note: "crosses" usually implies a trajectory check, but here we check if the point IS on the radial
        # The user said "booleà si travessa radial 234 exactament (o dins marge ±1º)"
        # We'll check if the turn start point is within the margin
        crosses_234 = abs(radial_bcn - RADIAL_TARGET) <= RADIAL_TOLERANCE
    
    return pd.Series({
        'callsign': row.get('callsign', 'UNKNOWN'),
        'time_despegue': row.get('time_despegue', np.nan), # Needs to be passed or available
        'time_turn': row.get('timestamp', np.nan),
        'time_seconds_turn': row.get('time_seconds', np.nan),
        'lat_turn': lat,
        'lon_turn': lon,
        'x_turn': row.get('x', np.nan),
        'y_turn': row.get('y', np.nan),
        'alt_turn': row.get('h', row.get('alt', np.nan)),
        'ra_turn': row.get('roll_angle', row.get('ra', np.nan)),
        'tta_turn': row.get('true_track_angle', row.get('tta', np.nan)),
        'hdg_turn': row.get('heading', row.get('hdg', np.nan)),
        'detection_method': method,
        'radial_bcn': radial_bcn,
        'crosses_234': crosses_234
    })

def process_turns(df_interpolated, df_starts=None):
    """
    Process all flights in the interpolated dataframe.
    Filters for RWY 24L departures (using starts info if available).
    """
    results = []
    
    # Get list of 24L departures if starts info is provided
    start_times = {}
    if df_starts is not None:
        # Create map callsign -> time_start_det
        # Ensure timestamps are datetime
        if not pd.api.types.is_datetime64_any_dtype(df_starts['time_start_det']):
             df_starts['time_start_det'] = pd.to_datetime(df_starts['time_start_det'], utc=True)
             
        for _, row in df_starts.iterrows():
            start_times[row['callsign']] = row['time_start_det']
        
    for callsign, group in df_interpolated.groupby('callsign'):
        # Filter by start time if available
        if callsign in start_times:
            start_time = start_times[callsign]
            # Ensure group timestamp is timezone aware if start_time is
            if group['timestamp'].dt.tz is None and start_time.tzinfo is not None:
                group = group.copy()
                group['timestamp'] = group['timestamp'].dt.tz_localize('UTC')
            elif group['timestamp'].dt.tz is not None and start_time.tzinfo is None:
                start_time = start_time.tz_localize('UTC')
                
            group = group[group['timestamp'] >= start_time]
            
        if len(group) < CONSISTENCY_WINDOW + 1:
            continue

        # Add time_despegue if available from group start
        # group['time_despegue'] = group['timestamp'].min() 
        
        res = detect_turn_start(group)
        if res is not None:
            results.append(res)
            
    if not results:
        return pd.DataFrame()
        
    return pd.DataFrame(results)
