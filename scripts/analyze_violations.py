"""
analyze_violations.py - Main script for separation violation analysis
Proyecto 3 - PGTA

Integrates all violation detection components:
- Radar separation (3 NM)
- Wake turbulence
- LoA compliance
"""

import sys
import os

# Add project root to sys.path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

import pandas as pd
from functions.compute_distance import compute_distance, get_twr_tma_distances
from functions.check_minima import check_minima_violations
from functions.check_wake_turbulence import check_wake_turbulence_violations
from functions.check_loa_compilance import check_loa_compliance
from functions.violation_summary import summarize_violations, export_summary_to_file
from functions.data_loader import load_and_filter_data


def main(radar_path="Inputs/P3_04h_08h_with_xy.csv"):
    print("="*80)
    print("SEPARATION VIOLATION ANALYSIS")
    print("="*80)
    print("Note: Analysis limited to RWY 24L and RWY 06R departures only")
    
    # === CONFIGURATION ===
    # radar_path is passed as argument
    plan_path = "Inputs/P3_DEP_LEBL.xlsx"
    starts_path = "Outputs/starts.csv"
    aircraft_class_path = "Inputs/Tabla_Clasificacion_aeronaves.xlsx"
    
    output_csv = "Outputs/violations_analysis.csv"
    output_summary = "Outputs/violations_summary.txt"
    
    # === STEP 1: LOAD AND FILTER DATA ===
    print("\n[1/5] Loading and filtering data (RWY 24L and 06R only)...")
    
    df_radar, df_plan = load_and_filter_data(radar_path, plan_path, verbose=True)

    # === ENFORCE STEREOGRAPHIC PROJECTION ===
    print("\n  Enforcing Stereographic Projection (2D Distance)...")
    from functions.geo_utils import add_xy_to_dataframe
    df_radar = add_xy_to_dataframe(df_radar, lat_col='LAT', lon_col='LON', x_col='X', y_col='Y')
    print("  -> X/Y coordinates recalculated from LAT/LON.")
    
    print(f"\n  Computing distances between consecutive pairs...")
    print("  Note: Distances are computed ONLY for consecutive departures based on ID.")
    
    # Compute distances for all consecutive pairs
    df_distances = compute_distance(
        df_xy=df_radar,
        callsign_col="callsign",  # Using normalized callsign from data_loader
        time_col="Time",
        x_col="X",
        y_col="Y",
        lat_col="LAT",
        lon_col="LON",
        excel_path=plan_path,
        threshold_twr_nm=0.5,
        only_same_runway=False,
        only_same_sid=False,
        flight_plan_df=df_plan
    )
    
    if len(df_distances) == 0:
        print("  ERROR: No distance data computed. Exiting.")
        return
    
    print(f"  Computed {len(df_distances)} distance measurements")
    
    # Plot distances for violating pairs (or a sample)
    # We need to identify violations first, but we can plot the raw distance profiles here if we want
    # Or better, wait until we identify violations in Step 3
    
    # === STEP 2: EXTRACT TWR/TMA DISTANCES ===
    print("\n[2/5] Extracting TWR and TMA distances...")
    
    df_twr_tma = get_twr_tma_distances(df_distances)
    
    if len(df_twr_tma) == 0:
        print("  ERROR: No TWR/TMA data extracted. Exiting.")
        return
    
    print(f"  Extracted data for {len(df_twr_tma)} flight pairs")
    
    # === STEP 3: CHECK VIOLATIONS ===
    print("\n[3/5] Checking violations...")
    
    # 3a. Radar minima (3 NM)
    print("  -> Checking radar separation minima (3 NM)...")
    df_with_minima, minima_stats = check_minima_violations(df_twr_tma, minima_nm=3.0)
    
    # Rename violation columns to match expected names
    df_with_minima = df_with_minima.rename(columns={
        'violation_twr': 'violation_radar_twr',
        'violation_tma': 'violation_radar_tma'
    })
    
    # 3b. Wake turbulence
    print("  -> Checking wake turbulence violations...")
    df_with_wake, wake_stats = check_wake_turbulence_violations(df_with_minima)
    
    # Rename wake violation columns
    df_with_wake = df_with_wake.rename(columns={
        'wake_violation_twr': 'violation_wake_twr',
        'wake_violation_tma': 'violation_wake_tma'
    })
    
    # 3c. LoA compliance
    print("  -> Checking LoA compliance...")
    df_with_loa = check_loa_compliance(df_with_wake, path_class=aircraft_class_path)
    
    # Add violation_loa column (inverse of loa_ok)
    df_with_loa['violation_loa'] = ~df_with_loa['loa_ok']
    
    # === STEP 4: PREPARE OUTPUT ===
    print("\n[4/5] Preparing output CSV...")
    
    # Select and order columns as per PDF requirements
    output_columns = [
        # Pair identification
        'callsign_preceding',
        'callsign_following',
        'id_preceding',
        'id_following',
        
        # TWR data
        'time_twr',
        'distance_twr_nm',
        
        # TMA data
        'time_tma',
        'distance_tma_nm',
        
        # Violation flags
        'violation_radar_twr',
        'violation_radar_tma',
        'violation_wake_twr',
        'violation_wake_tma',
        'violation_loa',
        
        # Aircraft categories
        'wake_cat_preceding',
        'wake_cat_following',
        'engine_group_preceding',
        'engine_group_following',
        
        # Runway and SID info
        'runway_preceding',
        'runway_following',
        'same_runway',
        'sid_preceding',
        'sid_following',
        'same_sid',
        
        # LoA requirements
        'loa_min_required_nm',
        'wake_minima_nm',
        
        # Aircraft types
        'ac_type_preceding',
        'ac_type_following',
    ]
    
    # Filter to only include columns that exist
    available_columns = [col for col in output_columns if col in df_with_loa.columns]
    df_output = df_with_loa[available_columns].copy()
    
    # Add hora_activacion_pv (time when pair becomes active - use time_twr)
    if 'time_twr' in df_output.columns:
        df_output.insert(2, 'hora_activacion_pv', df_output['time_twr'])
    
    # Save to CSV
    os.makedirs(os.path.dirname(output_csv), exist_ok=True)
    df_output.to_csv(output_csv, index=False)
    print(f"  Saved violations analysis to: {output_csv}")
    print(f"  Total pairs analyzed: {len(df_output)}")
    
    # === STEP 5: GENERATE SUMMARY STATISTICS ===
    print("\n[5/5] Generating summary statistics...")
    
    stats = summarize_violations(output_csv)
    export_summary_to_file(stats, output_summary)
    
    print("\n" + "="*80)
    print("ANALYSIS COMPLETE")
    print("="*80)
    print(f"\nOutput files:")
    print(f"  - Detailed analysis: {output_csv}")
    print(f"  - Summary statistics: {output_summary}")
    print()

if __name__ == "__main__":
    main()
