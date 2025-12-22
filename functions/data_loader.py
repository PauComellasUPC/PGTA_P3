"""
data_loader.py - Centralized data loading and filtering for P3 pipeline
Proyecto 3 - PGTA
"""

import pandas as pd
import numpy as np
import os
from typing import Tuple, Optional, List
import constants

import re

# Allowed runways for analysis
ALLOWED_RUNWAYS = ['LEBL-24L', 'LEBL-06R']


def _clean_waypoint_name(sid_value):
    """Extracts base name from SID (e.g., 'OLOXO' from 'OLOXO-C')."""
    return sid_value.split('-')[0] if isinstance(sid_value, str) else str(sid_value)

def _get_potential_waypoints(route_str):
    """Extracts potential 3-5 letter uppercase strings from route string."""
    if not isinstance(route_str, str):
        return []
    
    # 1. Matches (WAYPT) -> DIPES
    in_parens = re.findall(r'\(([A-Z]+)\)', route_str)
    
    # 2. Matches standalone words (approximate)
    tokens = route_str.replace('DCT', ' ').split()
    cleaned = []
    for t in tokens:
        # standard clean
        t = re.sub(r'[^A-Z]', '', t)
        if len(t) >= 3:
            cleaned.append(t)
            
    return set(in_parens + cleaned)

def _assign_missing_sids(df_plan: pd.DataFrame, verbose: bool = False) -> pd.DataFrame:
    """
    Fills missing 'ProcDesp' values by matching route waypoints to SID lookup tables.
    """
    # Load lookup tables
    try:
        sid_24l = pd.read_excel("Inputs/Tabla_misma_SID_24L.xlsx")
        sid_06r = pd.read_excel("Inputs/Tabla_misma_SID_06R.xlsx")
    except Exception as e:
        if verbose:
            print(f"  ! Warning: Could not load SID tables: {e}")
        return df_plan

    # Build lookup maps: Waypoint -> Full SID Name
    sids_24 = set()
    for col in sid_24l.columns:
        sids_24.update(sid_24l[col].dropna().tolist())
    
    sids_06 = set()
    for col in sid_06r.columns:
        sids_06.update(sid_06r[col].dropna().tolist())
    
    wp_map_24 = {_clean_waypoint_name(s): s for s in sids_24}
    wp_map_06 = {_clean_waypoint_name(s): s for s in sids_06}
    
    # Identify rows with missing SID
    mask_missing = (df_plan['ProcDesp'] == '-') | (df_plan['ProcDesp'].isna()) | (df_plan['ProcDesp'].astype(str).str.strip() == '')
    
    if verbose:
        print(f"  Found {mask_missing.sum()} flights with missing SID info. Attempting to recover...")
    
    fixed_count = 0
    
    for idx, row in df_plan[mask_missing].iterrows():
        rwy = row['PistaDesp']
        route = row['RutaSACTA']
        
        lookup = wp_map_24 if rwy == 'LEBL-24L' else (wp_map_06 if rwy == 'LEBL-06R' else None)
        
        if lookup is None:
            continue
            
        possible_wps = _get_potential_waypoints(route)
        
        found_sid = None
        for wp in possible_wps:
            if wp in lookup:
                found_sid = lookup[wp]
                break
        
        if found_sid:
            df_plan.at[idx, 'ProcDesp'] = found_sid
            fixed_count += 1
            
    if verbose:
        print(f"  -> Recovered SIDs for {fixed_count} flights.")
        
    return df_plan



def load_and_filter_data(
    radar_path: str = "Inputs/P3_04h_08h_with_xy.csv",
    plan_path: str = "Inputs/P3_DEP_LEBL.xlsx",
    verbose: bool = True
) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """
    Load radar and flight plan data, filtering for allowed runways only.
    
    Args:
        radar_path: Path to radar CSV file
        plan_path: Path to flight plan Excel file
        verbose: Whether to print loading information
        
    Returns:
        Tuple of (filtered_radar_df, flight_plan_df)
    """
    if verbose:
        print("Carregant i filtrant dades...")
        print(f"  Pistes permeses: {ALLOWED_RUNWAYS}")
    
    # Load flight plan
    if not os.path.exists(plan_path):
        raise FileNotFoundError(f"Flight plan not found: {plan_path}")
    
    df_plan = pd.read_excel(plan_path)
    
    if verbose:
        print(f"  Carregats {len(df_plan)} plans de vol")
    
    # === ASSIGN MISSING SIDS ===
    df_plan = _assign_missing_sids(df_plan, verbose=verbose)
    
    # Normalize callsigns
    df_plan['callsign_norm'] = df_plan['Indicativo'].astype(str).str.strip().str.upper()
    
    # Exclude specific callsigns that don't depart from studied runways
    EXCLUDED_CALLSIGNS = []
    df_plan = df_plan[~df_plan['callsign_norm'].isin(EXCLUDED_CALLSIGNS)]
    
    # Sort by date and time if available to ensure consistent ordering for duplicates
    sort_cols = []
    if 'Fecha' in df_plan.columns:
        sort_cols.append('Fecha')
    if 'Hora' in df_plan.columns:
        sort_cols.append('Hora')
    
    if sort_cols:
        if verbose:
            print(f"  Ordenant pla de vol per {sort_cols}...")
        df_plan = df_plan.sort_values(sort_cols)
    
    # === HANDLE DUPLICATE CALLSIGNS FIRST (before runway filtering) ===
    # Some aircraft depart multiple times, potentially from different runways.
    # We need to create unique IDs for each departure BEFORE filtering by runway.
    
    # Find duplicates
    duplicates = df_plan[df_plan.duplicated(subset=['callsign_norm'], keep=False)]
    if not duplicates.empty:
        if verbose:
            print(f"  Trobats {len(duplicates)} vols amb indicatius duplicats.")
            print(f"  Creant IDs únics per a cada sortida...")
        
        # Create a unique ID by combining callsign with a counter
        # Use groupby + cumcount to assign sequential numbers
        df_plan['callsign_suffix'] = df_plan.groupby('callsign_norm').cumcount() + 1
        
        # Create unique callsign only for duplicates
        df_plan['callsign_unique'] = df_plan.apply(
            lambda row: f"{row['callsign_norm']}_{row['callsign_suffix']}" 
            if row['callsign_norm'] in duplicates['callsign_norm'].values 
            else row['callsign_norm'],
            axis=1
        )
        
        # Store original callsign for reference
        df_plan['callsign_original'] = df_plan['callsign_norm']
        
        # Update callsign_norm to use unique IDs
        df_plan['callsign_norm'] = df_plan['callsign_unique']
        
        # Drop temporary column
        df_plan = df_plan.drop(columns=['callsign_suffix', 'callsign_unique'])
        
        if verbose:
            print(f"  Creats IDs únics per a {len(duplicates)} vols duplicats")
    
    # === NOW FILTER BY RUNWAY (after splitting) ===
    # This ensures that if ICC03_1 is from 24L and ICC03_2 is from 25R,
    # only ICC03_1 will be kept
    df_plan_filtered = df_plan[df_plan['PistaDesp'].isin(ALLOWED_RUNWAYS)].copy()
    
    if verbose:
        print(f"  Filtrat a {len(df_plan_filtered)} vols a les pistes {ALLOWED_RUNWAYS}")
        for runway in ALLOWED_RUNWAYS:
            count = len(df_plan_filtered[df_plan_filtered['PistaDesp'] == runway])
            print(f"    - {runway}: {count} vols")
    
    # Get valid callsigns (now unique)
    # Note: Radar data still has original callsigns, so we need to match them carefully
    valid_original_callsigns = set(df_plan_filtered['callsign_original'].unique()) if 'callsign_original' in df_plan_filtered.columns else set(df_plan_filtered['callsign_norm'].unique())
    
    # Load radar data
    if not os.path.exists(radar_path):
        raise FileNotFoundError(f"Radar data not found: {radar_path}")
    
    df_radar = pd.read_csv(radar_path, low_memory=False, sep=';', decimal=',')
    
    if verbose:
        print(f"  Loaded {len(df_radar)} radar records")
    
    # Normalize callsigns in radar data
    if 'TI' in df_radar.columns:
        df_radar['callsign'] = df_radar['TI'].astype(str).str.strip().str.upper()
    elif 'callsign' not in df_radar.columns:
        raise ValueError("Radar data must have 'TI' or 'callsign' column")
    
    # Filter radar data for valid callsigns (using original callsigns)
    df_radar_filtered = df_radar[df_radar['callsign'].isin(valid_original_callsigns)].copy()
    
    if verbose:
        print(f"  Filtered to {len(df_radar_filtered)} radar records for allowed runways")
    if verbose:
        print(f"  Filtered to {len(df_radar_filtered)} radar records for allowed runways")
    
    # === SPLIT RADAR DATA FOR DUPLICATE CALLSIGNS ===
    # Now we need to apply the same unique IDs (e.g. _1, _2) to the radar data
    # so we can distinguish between the valid departure and the invalid one.
    if 'callsign_original' in df_plan_filtered.columns:
        # Get list of callsigns that were split
        split_callsigns = df_plan_filtered[df_plan_filtered['callsign_norm'] != df_plan_filtered['callsign_original']]
        original_to_split = split_callsigns['callsign_original'].unique()
        
        if len(original_to_split) > 0:
            if verbose:
                print(f"  Splitting radar data for {len(original_to_split)} duplicate callsigns...")
            
            # Ensure radar data is sorted by time
            if 'Time' in df_radar_filtered.columns:
                # Create temporary timestamp for sorting and gap detection
                # Using a dummy date ensures we can calculate differences correctly
                df_radar_filtered['temp_time'] = pd.to_datetime(df_radar_filtered['Time'], format='%H:%M:%S', errors='coerce')
                
                # Sort by callsign and time
                df_radar_filtered = df_radar_filtered.sort_values(['callsign', 'temp_time'])
                
                # Iterate through each original callsign that needs splitting
                for original_cs in original_to_split:
                    # Get indices for this callsign
                    mask = df_radar_filtered['callsign'] == original_cs
                    if not mask.any():
                        continue
                    
                    # Get the subset
                    subset = df_radar_filtered[mask].copy()
                    
                    # Calculate time differences to find gaps
                    time_diff = subset['temp_time'].diff().dt.total_seconds()
                    time_diff = time_diff.fillna(0)
                    
                    # Identify flight IDs (1, 2, 3...)
                    flight_ids = (time_diff > 1800).cumsum() + 1
                    subset['flight_id'] = flight_ids
                    
                    # Get plan entries for this callsign to match against
                    plan_entries = df_plan_filtered[df_plan_filtered['callsign_original'] == original_cs].copy()
                    # Keep track of which plan entries have been used
                    plan_entries['used'] = False
                    
                    # Iterate through each detected radar track
                    for fid, group in subset.groupby('flight_id'):
                        # Determine runway geometrically
                        # Use first point
                        start_lat = group.iloc[0]['LAT']
                        start_lon = group.iloc[0]['LON']
                        
                        # Simple squared Euclidean distance is enough for comparison
                        dist_24l = (start_lat - constants.THR_24L_LAT)**2 + (start_lon - constants.THR_24L_LON)**2
                        dist_06r = (start_lat - constants.THR_06R_LAT)**2 + (start_lon - constants.THR_06R_LON)**2
                        
                        detected_runway = 'LEBL-24L' if dist_24l < dist_06r else 'LEBL-06R'
                        
                        # Find matching plan entry
                        # 1. Try to find unused entry with matching runway
                        match = plan_entries[
                            (plan_entries['PistaDesp'] == detected_runway) & 
                            (~plan_entries['used'])
                        ]
                        
                        if not match.empty:
                            # Found match by runway
                            matched_row = match.iloc[0]
                            new_id = matched_row['callsign_norm']
                            # Mark as used
                            plan_entries.loc[matched_row.name, 'used'] = True
                        else:
                            # No match by runway (or all used), try any unused entry (fallback to order)
                            fallback = plan_entries[~plan_entries['used']]
                            if not fallback.empty:
                                matched_row = fallback.iloc[0]
                                new_id = matched_row['callsign_norm']
                                plan_entries.loc[matched_row.name, 'used'] = True
                            else:
                                # No entries left? Should not happen if counts match
                                # Fallback to constructing ID manually
                                new_id = f"{original_cs}_{fid}"
                        
                        # Assign new ID to the group in the main dataframe
                        df_radar_filtered.loc[group.index, 'callsign'] = new_id
                        
                        # Assign new ID to the group in the main dataframe
                        df_radar_filtered.loc[group.index, 'callsign'] = new_id
                
                # Drop temp column
                df_radar_filtered = df_radar_filtered.drop(columns=['temp_time'])
                
                # === FINAL FILTERING OF RADAR DATA ===
                # Now that radar data has unique IDs (e.g. ICC03_1, ICC03_2),
                # we can filter it to match exactly what's in df_plan (e.g. only ICC03_1)
                valid_unique_callsigns = set(df_plan_filtered['callsign_norm'].unique())
                df_radar_filtered = df_radar_filtered[df_radar_filtered['callsign'].isin(valid_unique_callsigns)].copy()
                
                if verbose:
                    print(f"  Refiltered radar data to {len(df_radar_filtered)} records (matching unique IDs)")
    
    # Add 'Indicativo' column for backward compatibility with analysis scripts
    # that expect this column name instead of 'callsign_norm'
    df_plan_filtered['Indicativo'] = df_plan_filtered['callsign_norm']
    
    return df_radar_filtered, df_plan_filtered


def get_runway_for_callsign(callsign: str, df_plan: pd.DataFrame) -> Optional[str]:
    """
    Get the runway for a given callsign from flight plan data.
    
    Args:
        callsign: Aircraft callsign (normalized)
        df_plan: Flight plan DataFrame
        
    Returns:
        Runway string or None if not found
    """
    if 'callsign_norm' not in df_plan.columns:
        df_plan['callsign_norm'] = df_plan['Indicativo'].astype(str).str.strip().str.upper()
    
    match = df_plan[df_plan['callsign_norm'] == callsign]
    
    if len(match) > 0:
        return match.iloc[0]['PistaDesp']
    
    return None


def filter_by_runways(
    df: pd.DataFrame,
    df_plan: pd.DataFrame,
    callsign_col: str = 'callsign',
    runways: List[str] = None
) -> pd.DataFrame:
    """
    Filter a DataFrame to include only flights from specified runways.
    
    Args:
        df: DataFrame to filter (must have callsign column)
        df_plan: Flight plan DataFrame with runway information
        callsign_col: Name of callsign column in df
        runways: List of allowed runways (default: ALLOWED_RUNWAYS)
        
    Returns:
        Filtered DataFrame
    """
    if runways is None:
        runways = ALLOWED_RUNWAYS
    
    # Ensure flight plan has normalized callsigns
    if 'callsign_norm' not in df_plan.columns:
        df_plan['callsign_norm'] = df_plan['Indicativo'].astype(str).str.strip().str.upper()
    
    # Filter flight plan for allowed runways
    df_plan_filtered = df_plan[df_plan['PistaDesp'].isin(runways)]
    
    # Get valid callsigns
    valid_callsigns = set(df_plan_filtered['callsign_norm'].unique())
    
    # Filter input DataFrame
    return df[df[callsign_col].isin(valid_callsigns)].copy()
