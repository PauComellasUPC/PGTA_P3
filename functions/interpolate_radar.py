"""
interpolate_radar.py - Resample radar data from 4s/16s to 1s intervals
Proyecto 3 - PGTA
"""

import pandas as pd
import numpy as np
from typing import Optional

def interpolate_to_1s(df: pd.DataFrame, 
                      callsign_col: str = 'callsign',
                      time_col: str = 'timestamp') -> pd.DataFrame:
    """
    Resample radar data to 1s intervals using appropriate interpolation methods.
    
    Interpolation methods:
    - Position (x, y): Linear 2D interpolation
    - Altitude: IVV-based derivative: Alt(t+k) = Alt(t) + IVV(t)*(k/60)
    - 4s parameters (IAS, HDG, IVV): Hold constant (forward fill)
    - 16s parameters (RA, TTA, GS, TAR): Hold constant (forward fill)
    
    Args:
        df: DataFrame with radar data, must contain at minimum:
            - callsign_col: Flight identifier
            - time_col: Timestamp column (datetime or seconds)
            - x, y: Stereographic coordinates (NM)
            - h or alt: Altitude (ft)
            - ivv: Inertial vertical velocity (ft/min)
        callsign_col: Name of callsign column
        time_col: Name of timestamp column
        
    Returns:
        DataFrame resampled to 1s intervals
    """
    
    # Ensure time is numeric (seconds from start)
    df = df.copy()
    
    # Convert timestamp to seconds if it's datetime
    if pd.api.types.is_datetime64_any_dtype(df[time_col]):
        # Get seconds from first timestamp
        first_time = df[time_col].min()
        df['time_seconds'] = (df[time_col] - first_time).dt.total_seconds()
        time_numeric = 'time_seconds'
    else:
        time_numeric = time_col
        
    # Group by callsign and interpolate each track
    results = []
    
    for callsign, group in df.groupby(callsign_col):
        # Sort by time
        group = group.sort_values(time_numeric).reset_index(drop=True)
        
        if len(group) < 2:
            # Not enough points to interpolate
            results.append(group)
            continue
            
        # Create 1s time grid
        t_min = float(group[time_numeric].min())
        t_max = float(group[time_numeric].max())
        
        # Ensure we have a valid range
        if np.isnan(t_min) or np.isnan(t_max) or t_max <= t_min:
            results.append(group)
            continue
            
        time_grid = np.arange(t_min, t_max + 1, 1.0)  # 1s intervals
        
        # Create new DataFrame for interpolated data
        interp_df = pd.DataFrame({time_numeric: time_grid})
        interp_df[callsign_col] = callsign
        
        # 1. Interpolate position (x, y) - Linear 2D
        if 'x' in group.columns and 'y' in group.columns:
            interp_df['x'] = np.interp(time_grid, group[time_numeric], group['x'])
            interp_df['y'] = np.interp(time_grid, group[time_numeric], group['y'])
        
        # 2. Interpolate altitude using IVV derivative
        # Alt(t+k) = Alt(t) + IVV(t)*(k/60) for k in seconds
        alt_col = 'h' if 'h' in group.columns else 'alt' if 'alt' in group.columns else None
        
        if alt_col and 'ivv' in group.columns:
            # Vectorized IVV-based altitude interpolation
            # For each 1s point, find the previous known point and calculate altitude
            
            # Use searchsorted to find indices efficiently
            known_times = group[time_numeric].values
            known_alts = group[alt_col].values
            known_ivvs = group['ivv'].fillna(0).values
            
            # Find the index of the last known point before or at each time_grid point
            indices = np.searchsorted(known_times, time_grid, side='right') - 1
            indices = np.clip(indices, 0, len(known_times) - 1)
            
            # Get the previous altitude, IVV, and time for each grid point
            prev_alts = known_alts[indices]
            prev_ivvs = known_ivvs[indices]
            prev_times = known_times[indices]
            
            # Calculate time difference in seconds
            dt = time_grid - prev_times
            
            # Calculate altitude: Alt(t) = Alt(t_prev) + IVV(t_prev) * (t - t_prev) / 60
            alt_values = prev_alts + prev_ivvs * (dt / 60.0)
            
            interp_df[alt_col] = alt_values
            interp_df['ivv'] = prev_ivvs  # Hold IVV constant
        elif alt_col:
            # No IVV, just linear interpolation
            interp_df[alt_col] = np.interp(time_grid, group[time_numeric], group[alt_col])
            
        # 3. Interpolate 4s parameters (IAS, HDG, IVV)
        # IAS, IVV: Linear
        # HDG: Angular
        
        # IAS
        if 'ias' in group.columns:
             interp_df['ias'] = np.interp(time_grid, group[time_numeric], group['ias'])
        elif 'indicated_airspeed' in group.columns:
             interp_df['indicated_airspeed'] = np.interp(time_grid, group[time_numeric], group['indicated_airspeed'])
             
        # HDG (Angular)
        hdg_col = 'hdg' if 'hdg' in group.columns else 'heading' if 'heading' in group.columns else None
        if hdg_col:
            interp_df[hdg_col] = interpolate_angles(time_grid, group[time_numeric].values, group[hdg_col].values)
            
        # IVV (if not already handled by Alt logic)
        if 'ivv' in group.columns and 'ivv' not in interp_df.columns:
             interp_df['ivv'] = np.interp(time_grid, group[time_numeric], group['ivv'])

        # 4. Interpolate 16s parameters (RA, TTA, GS, TAR)
        # RA, TTA: Angular
        # GS, TAR: Linear
        
        # RA
        ra_col = 'ra' if 'ra' in group.columns else 'roll_angle' if 'roll_angle' in group.columns else None
        if ra_col:
            # RA is usually -180 to 180. np.unwrap handles jumps > pi.
            # If RA is -180..180, unwrap works fine.
            interp_df[ra_col] = interpolate_angles(time_grid, group[time_numeric].values, group[ra_col].values)
            
        # TTA
        tta_col = 'tta' if 'tta' in group.columns else 'true_track_angle' if 'true_track_angle' in group.columns else None
        if tta_col:
            interp_df[tta_col] = interpolate_angles(time_grid, group[time_numeric].values, group[tta_col].values)
            
        # GS
        gs_col = 'gs' if 'gs' in group.columns else 'ground_speed' if 'ground_speed' in group.columns else None
        if gs_col:
            interp_df[gs_col] = np.interp(time_grid, group[time_numeric], group[gs_col])
            
        # TAR
        tar_col = 'tar' if 'tar' in group.columns else 'track_angle_rate' if 'track_angle_rate' in group.columns else None
        if tar_col:
            interp_df[tar_col] = np.interp(time_grid, group[time_numeric], group[tar_col])
                
        # 5. Copy other columns (lat, lon, track_number, etc.) using forward fill or interpolation
        # We prefer forward fill for categorical/ID columns, and maybe linear for others?
        # To be safe, we'll stick to the existing logic for "other" columns, 
        # but ensure we don't overwrite what we just interpolated.
        
        processed_cols = ['x', 'y', alt_col, 'ivv', 'ias', 'indicated_airspeed', hdg_col, ra_col, tta_col, gs_col, tar_col]
        processed_cols = [c for c in processed_cols if c is not None]
        
        other_cols = [col for col in group.columns 
                     if col not in [callsign_col, time_numeric] + processed_cols]
        
        for col in other_cols:
            if pd.api.types.is_numeric_dtype(group[col]):
                # Numeric: try interpolation
                try:
                    interp_df[col] = np.interp(time_grid, group[time_numeric], group[col], 
                                              left=np.nan, right=np.nan)
                except:
                    # Forward fill if interpolation fails
                    temp = pd.merge_asof(interp_df.sort_values(time_numeric),
                                        group[[time_numeric, col]].sort_values(time_numeric),
                                        on=time_numeric,
                                        direction='backward')
                    interp_df[col] = temp[col].values
            else:
                # Non-numeric: forward fill
                temp = pd.merge_asof(interp_df.sort_values(time_numeric),
                                    group[[time_numeric, col]].sort_values(time_numeric),
                                    on=time_numeric,
                                    direction='backward')
                interp_df[col] = temp[col].values
                
        results.append(interp_df)
    
    # Concatenate all tracks
    if results:
        final_df = pd.concat(results, ignore_index=True)
        return final_df.sort_values([callsign_col, time_numeric]).reset_index(drop=True)
    else:
        return pd.DataFrame()

def interpolate_angles(target_times, known_times, known_angles):
    """
    Interpolate angles handling wrap-around (0-360 or -180-180).
    """
    # Convert to radians
    known_rad = np.deg2rad(known_angles)
    # Unwrap
    known_unwrapped = np.unwrap(known_rad)
    # Interpolate
    target_unwrapped = np.interp(target_times, known_times, known_unwrapped)
    # Wrap back to degrees (result will be continuous, but we might want to normalize to 0-360 or -180-180)
    # If input was 0-360, we normalize to 0-360.
    # If input was -180-180, we normalize to -180-180?
    # Actually, np.rad2deg returns the unwrapped value.
    # We should normalize based on input range?
    # For simplicity, we normalize to 0-360 for HDG/TTA.
    # For RA, it might be signed.
    # Let's just return degrees. If it was -10 and goes to +10, it passes through 0.
    # If it was 350 and goes to 10, unwrap makes it 350 -> 370.
    # We should probably normalize to 0-360 for TTA/HDG.
    # But for RA, we might want -180 to 180.
    # Let's check the range of input.
    
    res_deg = np.rad2deg(target_unwrapped)
    
    # Heuristic: if input min < 0, assume -180 to 180. Else 0-360.
    if np.min(known_angles) < 0:
        # Normalize to -180 to 180
        return (res_deg + 180) % 360 - 180
    else:
        # Normalize to 0-360
        return res_deg % 360
