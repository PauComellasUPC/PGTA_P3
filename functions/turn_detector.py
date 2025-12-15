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
CONSISTENCY_WINDOW = 1      # seconds (Immediate detection)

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
    1. Prefer RA > RA_THRESHOLD (Immediate)
    2. Fallback: TTA derivative > TAR_THRESHOLD (Immediate)
    3. Fallback: Heading derivative > HDG_THRESHOLD (Immediate)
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

def process_turns(df_interpolated, df_plan=None, df_starts=None):
    """
    Process all flights in the interpolated dataframe.
    Filters for RWY 24L departures using df_plan info.
    Applies start-time buffer filter using calculated starts (df_starts) + TURN_START_BUFFER_SEC.
    """
    results = []
    
    # Build map of start times
    # Priority: Calculated Start (df_starts) -> ATOT (df_plan) -> First timestamp
    
    start_time_map = {}
    
    # 1. Load ATOTs as fallback
    if df_plan is not None:
        base_date = pd.Timestamp('2000-01-01')
        for _, row in df_plan.iterrows():
            cs = row.get('Indicativo', row.get('callsign'))
            atot_val = row.get('ATOT')
            if pd.isna(atot_val): continue
            try:
                if hasattr(atot_val, 'total_seconds'):
                    dt = base_date + atot_val
                elif hasattr(atot_val, 'hour'):
                     dt = base_date.replace(hour=atot_val.hour, minute=atot_val.minute, second=atot_val.second)
                else:
                    s = str(atot_val).strip()
                    s = s.replace(':', '.', 1) if s.count(':') == 3 else s
                    dt = base_date + pd.to_timedelta(s)
                start_time_map[cs] = dt
            except: pass

    # 2. Load Calculated Starts (Preferred)
    if df_starts is not None:
        if 'time_start_det' in df_starts.columns:
            # existing starts.csv usually has 'time_start_det'
            # Ensure datetime
            if not pd.api.types.is_datetime64_any_dtype(df_starts['time_start_det']):
                 # Usually assumes UTC or naive matching project convention
                 df_starts['time_start_det'] = pd.to_datetime(df_starts['time_start_det'], utc=True)
            
            for _, row in df_starts.iterrows():
                cs = row['callsign']
                start_time_map[cs] = row['time_start_det']

    for callsign, group in df_interpolated.groupby('callsign'):
        # Determine reference start time
        ref_time = start_time_map.get(callsign)
        
        # Apply Buffer
        if ref_time is not None:
            # Add buffer
            start_threshold = ref_time + pd.Timedelta(seconds=constants.TURN_START_BUFFER_SEC)
            
            # Align Timezones
            if group['timestamp'].dt.tz is None and start_threshold.tzinfo is not None:
                group = group.copy()
                group['timestamp'] = group['timestamp'].dt.tz_localize('UTC')
            elif group['timestamp'].dt.tz is not None and start_threshold.tzinfo is None:
                start_threshold = start_threshold.tz_localize('UTC')
                
            # Filter
            group = group[group['timestamp'] >= start_threshold]
        
        if len(group) < CONSISTENCY_WINDOW + 1:
            continue

        res = detect_turn_start(group)
        if res is not None:
            results.append(res)
            
    if not results:
        return pd.DataFrame()
        
    return pd.DataFrame(results)
