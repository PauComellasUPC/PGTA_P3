"""
noise_monitor.py - Analyze aircraft trajectory distances to noise monitor
Proyecto 3 - PGTA
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from typing import Tuple, Optional, Union, Dict
from functions.geo_utils import latlon_to_xy

# Conversion constant
NM_TO_METERS = 1852.0
METERS_TO_NM = 1.0 / NM_TO_METERS


def compute_min_distance_to_point(
    x_traj: np.ndarray,
    y_traj: np.ndarray,
    t_traj: np.ndarray,
    x_point: float,
    y_point: float
) -> Tuple[float, float, int]:
    """
    Compute minimum 2D horizontal distance from trajectory to a fixed point.
    
    Uses vectorized NumPy operations for efficiency.
    
    Args:
        x_traj: Array of x coordinates (NM)
        y_traj: Array of y coordinates (NM)
        t_traj: Array of timestamps (seconds or datetime)
        x_point: X coordinate of the point (NM)
        y_point: Y coordinate of the point (NM)
        
    Returns:
        Tuple of (min_distance_NM, timestamp_at_min, index_at_min)
    """
    # Compute distances vectorized
    dx = x_traj - x_point
    dy = y_traj - y_point
    distances_nm = np.sqrt(dx**2 + dy**2)
    
    # Find minimum
    idx_min = np.argmin(distances_nm)
    min_dist_nm = distances_nm[idx_min]
    time_at_min = t_traj[idx_min]
    
    return min_dist_nm, time_at_min, idx_min


def analyze_trajectory_to_monitor(
    df_trajectory: pd.DataFrame,
    monitor_lat: Optional[float] = None,
    monitor_lon: Optional[float] = None,
    monitor_x: Optional[float] = None,
    monitor_y: Optional[float] = None,
    x_col: str = 'x',
    y_col: str = 'y',
    time_col: str = 'time_seconds',
    callsign_col: str = 'callsign'
) -> pd.Series:
    """
    Analyze a single trajectory's minimum distance to a noise monitor.
    
    Args:
        df_trajectory: DataFrame with trajectory data for one flight
        monitor_lat: Monitor latitude (if not providing x, y)
        monitor_lon: Monitor longitude (if not providing x, y)
        monitor_x: Monitor x coordinate in NM (projected)
        monitor_y: Monitor y coordinate in NM (projected)
        x_col: Column name for x coordinate
        y_col: Column name for y coordinate
        time_col: Column name for time
        callsign_col: Column name for callsign
        
    Returns:
        Series with callsign, time_despegue, time_min_dist, min_dist_NM
    """
    # Validate input
    if len(df_trajectory) == 0:
        return pd.Series(dtype=float)
        
    # Get monitor coordinates
    if monitor_x is None or monitor_y is None:
        if monitor_lat is None or monitor_lon is None:
            raise ValueError("Must provide either (monitor_lat, monitor_lon) or (monitor_x, monitor_y)")
        monitor_x, monitor_y = latlon_to_xy(monitor_lat, monitor_lon)
    
    # Extract trajectory arrays
    x_traj = df_trajectory[x_col].values
    y_traj = df_trajectory[y_col].values
    t_traj = df_trajectory[time_col].values
    
    # Compute minimum distance
    min_dist_nm, time_at_min, idx_min = compute_min_distance_to_point(
        x_traj, y_traj, t_traj, monitor_x, monitor_y
    )
    
    # Get callsign and takeoff time
    callsign = df_trajectory[callsign_col].iloc[0] if callsign_col in df_trajectory.columns else 'UNKNOWN'
    
    # Get takeoff time (first timestamp or from 'timestamp' column if available)
    if 'timestamp' in df_trajectory.columns:
        time_despegue = df_trajectory['timestamp'].min()
        time_min_dist_ts = df_trajectory['timestamp'].iloc[idx_min]
    else:
        time_despegue = t_traj[0]
        time_min_dist_ts = time_at_min
    
    return pd.Series({
        'callsign': callsign,
        'time_despegue': time_despegue,
        'time_min_dist': time_min_dist_ts,
        'min_dist_NM': min_dist_nm,
        'x_min': x_traj[idx_min],
        'y_min': y_traj[idx_min]
    })


def analyze_all_trajectories(
    df_trajectories: pd.DataFrame,
    monitor_lat: Optional[float] = None,
    monitor_lon: Optional[float] = None,
    monitor_x: Optional[float] = None,
    monitor_y: Optional[float] = None,
    callsign_col: str = 'callsign'
) -> pd.DataFrame:
    """
    Analyze all trajectories in a DataFrame.
    
    Args:
        df_trajectories: DataFrame with all trajectory data
        monitor_lat: Monitor latitude
        monitor_lon: Monitor longitude
        monitor_x: Monitor x coordinate (NM)
        monitor_y: Monitor y coordinate (NM)
        callsign_col: Column name for callsign grouping
        
    Returns:
        DataFrame with one row per trajectory containing distance analysis
    """
    results = []
    
    for callsign, group in df_trajectories.groupby(callsign_col):
        try:
            result = analyze_trajectory_to_monitor(
                group,
                monitor_lat=monitor_lat,
                monitor_lon=monitor_lon,
                monitor_x=monitor_x,
                monitor_y=monitor_y,
                callsign_col=callsign_col
            )
            if not result.empty:
                results.append(result)
        except Exception as e:
            print(f"Error analyzing {callsign}: {e}")
            continue
    
    if not results:
        return pd.DataFrame()
        
    return pd.DataFrame(results).reset_index(drop=True)


def plot_trajectory_with_sonometre(
    df_trajectory: pd.DataFrame,
    callsign: str,
    monitor_x: float,
    monitor_y: float,
    output_path: Optional[str] = None,
    x_col: str = 'x',
    y_col: str = 'y'
) -> None:
    """
    Plot a trajectory with the noise monitor location and minimum distance point.
    
    Args:
        df_trajectory: DataFrame with trajectory data
        callsign: Callsign to plot
        monitor_x: Monitor x coordinate (NM)
        monitor_y: Monitor y coordinate (NM)
        output_path: Path to save PNG (if None, shows plot)
        x_col: Column name for x coordinate
        y_col: Column name for y coordinate
    """
    # Filter for specific callsign
    traj = df_trajectory[df_trajectory['callsign'] == callsign].copy()
    
    if len(traj) == 0:
        print(f"No data found for callsign: {callsign}")
        return
    
    # Sort by time
    if 'time_seconds' in traj.columns:
        traj = traj.sort_values('time_seconds')
    
    # Get trajectory coordinates
    x_traj = traj[x_col].values
    y_traj = traj[y_col].values
    
    # Compute minimum distance point
    min_dist_nm, _, idx_min = compute_min_distance_to_point(
        x_traj, y_traj, np.arange(len(x_traj)), monitor_x, monitor_y
    )
    
    x_min = x_traj[idx_min]
    y_min = y_traj[idx_min]
    
    # Create plot
    fig, ax = plt.subplots(figsize=(10, 8))
    
    # Plot trajectory
    ax.plot(x_traj, y_traj, 'b-', linewidth=2, label='Trajectory', alpha=0.7)
    ax.plot(x_traj[0], y_traj[0], 'go', markersize=10, label='Start', zorder=5)
    
    # Plot noise monitor
    ax.plot(monitor_x, monitor_y, 'rs', markersize=12, label='Noise Monitor', zorder=5)
    
    # Plot minimum distance point
    ax.plot(x_min, y_min, 'mo', markersize=10, label=f'Min Dist Point ({min_dist_nm:.2f} NM)', zorder=5)
    
    # Draw line from monitor to min point
    ax.plot([monitor_x, x_min], [monitor_y, y_min], 'r--', linewidth=1, alpha=0.5)
    
    # Labels and formatting
    ax.set_xlabel('X (NM)', fontsize=12)
    ax.set_ylabel('Y (NM)', fontsize=12)
    ax.set_title(f'Trajectory: {callsign}\nMin Distance to Monitor: {min_dist_nm:.3f} NM', fontsize=14)
    ax.legend(loc='best', fontsize=10)
    ax.grid(True, alpha=0.3)
    ax.set_aspect('equal', adjustable='box')
    
    plt.tight_layout()
    
    # Save or show
    if output_path:
        plt.savefig(output_path, dpi=150, bbox_inches='tight')
        print(f"Plot saved to: {output_path}")
    else:
        plt.show()
    
    plt.close()
