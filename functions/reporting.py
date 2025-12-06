"""
reporting.py - Consolidated reporting and visualization for P3 pipeline
Proyecto 3 - PGTA

This module consolidates all partial outputs from the analysis pipeline and
generates master reports, statistics, and visualizations.
"""

import pandas as pd
import numpy as np
import json
import os
from pathlib import Path
from typing import Dict, List, Optional, Tuple
import matplotlib.pyplot as plt

# Set plotting style
plt.rcParams['figure.figsize'] = (10, 6)
plt.style.use('seaborn-v0_8-whitegrid' if 'seaborn-v0_8-whitegrid' in plt.style.available else 'default')


def load_pipeline_outputs(
    violations_path: str = "Outputs/violations_analysis.csv",
    turns_path: str = "Outputs/turns_analysis.csv",
    ias_path: str = "Outputs/ias_analysis.csv",
    noise_path: str = "Outputs/noise_monitor_analysis.csv",
    plan_path: str = "Inputs/P3_DEP_LEBL.xlsx"
) -> Dict[str, pd.DataFrame]:
    """
    Load all partial CSV outputs from the P3 pipeline.
    
    Args:
        violations_path: Path to separation violations CSV
        turns_path: Path to turn detection CSV
        ias_path: Path to IAS analysis CSV
        noise_path: Path to noise monitor CSV
        plan_path: Path to flight plan Excel
        
    Returns:
        Dictionary with DataFrames: 'violations', 'turns', 'ias', 'noise', 'plan'
    """
    data = {}
    
    # Load violations (pair-based)
    if os.path.exists(violations_path):
        data['violations'] = pd.read_csv(violations_path)
        print(f"Loaded violations: {len(data['violations'])} pairs")
    else:
        print(f"Warning: {violations_path} not found")
        data['violations'] = pd.DataFrame()
    
    # Load turns (flight-based)
    if os.path.exists(turns_path):
        data['turns'] = pd.read_csv(turns_path)
        print(f"Loaded turns: {len(data['turns'])} flights")
    else:
        print(f"Warning: {turns_path} not found")
        data['turns'] = pd.DataFrame()
    
    # Load IAS (flight-based)
    if os.path.exists(ias_path):
        data['ias'] = pd.read_csv(ias_path)
        print(f"Loaded IAS: {len(data['ias'])} flights")
    else:
        print(f"Warning: {ias_path} not found")
        data['ias'] = pd.DataFrame()
    
    # Load noise (flight-based)
    if os.path.exists(noise_path):
        data['noise'] = pd.read_csv(noise_path)
        print(f"Loaded noise: {len(data['noise'])} flights")
        
        # Apply geographic filter to noise data
        # Only include flights that start within valid runway boundaries
        if not data['noise'].empty and 'callsign' in data['noise'].columns:
            print("  Applying geographic filter to noise data...")
            
            # Load radar data to check start points
            radar_path_for_filter = "Inputs/P3_04h_08h_with_xy.csv"
            if os.path.exists(radar_path_for_filter):
                try:
                    import constants
                    from functions.geo_utils import point_in_quadrilateral
                    
                    df_radar_temp = pd.read_csv(radar_path_for_filter)
                    
                    # Normalize callsigns
                    if 'Indicativo' in df_radar_temp.columns:
                        df_radar_temp['callsign'] = df_radar_temp['Indicativo'].astype(str).str.strip().str.upper()
                    
                    # Get first point for each flight
                    valid_callsigns_geo = set()
                    for callsign in df_radar_temp['callsign'].unique():
                        flight_data = df_radar_temp[df_radar_temp['callsign'] == callsign].sort_values('Time')
                        if len(flight_data) > 0:
                            first_point = flight_data.iloc[0]
                            if 'LAT' in first_point and 'LON' in first_point:
                                lat = first_point['LAT']
                                lon = first_point['LON']
                                
                                # Check if start point is within valid geographic boundaries
                                if point_in_quadrilateral(lat, lon, constants.VALID_START_SQUARE_CORNERS):
                                    valid_callsigns_geo.add(callsign)
                    
                    # Filter noise data to only include flights with valid start points
                    data['noise'] = data['noise'][data['noise']['callsign'].isin(valid_callsigns_geo)].copy()
                    print(f"  After geographic filter: {len(data['noise'])} flights")
                    
                except Exception as e:
                    print(f"  Warning: Could not apply geographic filter to noise data: {e}")
    else:
        print(f"Warning: {noise_path} not found")
        data['noise'] = pd.DataFrame()
    
    # Load flight plan
    if os.path.exists(plan_path):
        # Use data_loader to filter flight plan if available
        try:
            from functions.data_loader import load_and_filter_data
            # We only want the plan, so we can ignore radar or just use the filter logic
            # But load_and_filter_data loads both.
            # Let's just load and then filter using the logic from data_loader
            from functions.data_loader import ALLOWED_RUNWAYS
            
            df_plan = pd.read_excel(plan_path)
            
            # Filter
            if 'PistaDesp' in df_plan.columns:
                df_plan = df_plan[df_plan['PistaDesp'].isin(ALLOWED_RUNWAYS)].copy()
                print(f"Loaded flight plan: {len(df_plan)} flights (filtered for {ALLOWED_RUNWAYS})")
            else:
                print(f"Loaded flight plan: {len(df_plan)} flights (unfiltered - PistaDesp not found)")
            
            data['plan'] = df_plan
            
        except ImportError:
            # Fallback if data_loader not found (e.g. if running independently)
            data['plan'] = pd.read_excel(plan_path)
            print(f"Loaded flight plan: {len(data['plan'])} flights (unfiltered)")
    else:
        print(f"Warning: {plan_path} not found")
        data['plan'] = pd.DataFrame()
    
    return data


def create_master_events(data: Dict[str, pd.DataFrame]) -> pd.DataFrame:
    """
    Create consolidated master_events.csv with all required fields.
    
    Required fields per project PDF:
    - Pair callsigns
    - ATOT (Actual Time of Takeoff)
    - TWR ToD and distance
    - TMA ToD and distance
    - Radar separation violations (TWR/TMA)
    - Wake turbulence violations (TWR/TMA)
    - LoA violations
    - Wake categories
    - Engine types
    - SID pair
    - Aircraft models
    - Runway
    
    Args:
        data: Dictionary of DataFrames from load_pipeline_outputs()
        
    Returns:
        Consolidated DataFrame with all events
    """
    df_violations = data.get('violations', pd.DataFrame())
    
    if df_violations.empty:
        print("Warning: No violations data to consolidate")
        return pd.DataFrame()
    
    # Start with violations (pair-based data)
    master = df_violations.copy()
    
    # Rename/standardize columns to match PDF requirements
    column_mapping = {
        'callsign_preceding': 'callsign_1',
        'callsign_following': 'callsign_2',
        'time_twr': 'twr_tod',
        'distance_twr_nm': 'twr_distance_nm',
        'time_tma': 'tma_tod',
        'distance_tma_nm': 'tma_distance_nm',
        'violation_radar_twr': 'radar_violation_twr',
        'violation_radar_tma': 'radar_violation_tma',
        'violation_wake_twr': 'wake_violation_twr',
        'violation_wake_tma': 'wake_violation_tma',
        'violation_loa': 'loa_violation',
        'wake_cat_preceding': 'wake_cat_1',
        'wake_cat_following': 'wake_cat_2',
        'engine_group_preceding': 'engine_type_1',
        'engine_group_following': 'engine_type_2',
        'sid_preceding': 'sid_1',
        'sid_following': 'sid_2',
        'ac_type_preceding': 'aircraft_model_1',
        'ac_type_following': 'aircraft_model_2',
        'runway_preceding': 'runway_1',
        'runway_following': 'runway_2',
        'loa_min_required_nm': 'loa_min_distance_nm'
    }
    
    master = master.rename(columns=column_mapping)
    
    # Add ATOT (use hora_activacion_pv or time_twr as proxy)
    if 'hora_activacion_pv' in master.columns:
        master['atot'] = master['hora_activacion_pv']
    elif 'twr_tod' in master.columns:
        master['atot'] = master['twr_tod']
    
    # Validate required columns
    required_cols = [
        'callsign_1', 'callsign_2',
        'twr_tod', 'twr_distance_nm',
        'radar_violation_twr', 'radar_violation_tma',
        'wake_violation_twr', 'wake_violation_tma',
        'loa_violation',
        'wake_cat_1', 'wake_cat_2',
        'sid_1', 'sid_2',
        'runway_1'
    ]
    
    missing_cols = [col for col in required_cols if col not in master.columns]
    if missing_cols:
        print(f"Warning: Missing required columns: {missing_cols}")
    
    return master


def generate_summary_statistics(
    master: pd.DataFrame,
    output_json: str = "Outputs/summary_statistics.json",
    output_csv: str = "Outputs/summary_statistics.csv"
) -> Dict:
    """
    Generate comprehensive summary statistics.
    
    Includes:
    - Percentage of violations per runway and ATC zone
    - Percentage by violation type
    - Statistical metrics by airline, aircraft type, SID, wake category
    
    Args:
        master: Master events DataFrame
        output_json: Path to save JSON summary
        output_csv: Path to save CSV summary
        
    Returns:
        Dictionary with all statistics
    """
    stats = {
        'total_pairs': len(master),
        'by_runway': {},
        'by_zone': {},
        'by_violation_type': {},
        'by_wake_category': {},
        'by_sid': {},
        'by_aircraft_type': {}
    }
    
    # === BY RUNWAY ===
    if 'runway_1' in master.columns:
        for runway in master['runway_1'].unique():
            if pd.isna(runway):
                continue
            
            subset = master[master['runway_1'] == runway]
            stats['by_runway'][str(runway)] = {
                'total_pairs': len(subset),
                'radar_twr_violations': int(subset.get('radar_violation_twr', pd.Series(0)).sum()),
                'radar_tma_violations': int(subset.get('radar_violation_tma', pd.Series(0)).sum()),
                'wake_twr_violations': int(subset.get('wake_violation_twr', pd.Series(0)).sum()),
                'wake_tma_violations': int(subset.get('wake_violation_tma', pd.Series(0)).sum()),
                'loa_violations': int(subset.get('loa_violation', pd.Series(0)).sum()),
                'twr_distance_mean': float(subset.get('twr_distance_nm', pd.Series(np.nan)).mean()),
                'twr_distance_std': float(subset.get('twr_distance_nm', pd.Series(np.nan)).std()),
                'tma_distance_mean': float(subset.get('tma_distance_nm', pd.Series(np.nan)).mean()),
                'tma_distance_std': float(subset.get('tma_distance_nm', pd.Series(np.nan)).std())
            }
    
    # === BY ZONE ===
    total = len(master)
    stats['by_zone']['TWR'] = {
        'pairs_analyzed': int(master.get('twr_distance_nm', pd.Series()).notna().sum()),
        'radar_violations': int(master.get('radar_violation_twr', pd.Series(0)).sum()),
        'wake_violations': int(master.get('wake_violation_twr', pd.Series(0)).sum()),
        'loa_violations': int(master.get('loa_violation', pd.Series(0)).sum()),
        'violation_pct': float(master.get('radar_violation_twr', pd.Series(0)).sum() / total * 100) if total > 0 else 0
    }
    
    stats['by_zone']['TMA'] = {
        'pairs_analyzed': int(master.get('tma_distance_nm', pd.Series()).notna().sum()),
        'radar_violations': int(master.get('radar_violation_tma', pd.Series(0)).sum()),
        'wake_violations': int(master.get('wake_violation_tma', pd.Series(0)).sum()),
        'violation_pct': float(master.get('radar_violation_tma', pd.Series(0)).sum() / total * 100) if total > 0 else 0
    }
    
    # === BY VIOLATION TYPE ===
    for vtype in ['radar_violation_twr', 'radar_violation_tma', 'wake_violation_twr', 'wake_violation_tma', 'loa_violation']:
        if vtype in master.columns:
            count = int(master[vtype].sum())
            stats['by_violation_type'][vtype] = {
                'count': count,
                'percentage': float(count / total * 100) if total > 0 else 0
            }
    
    # === BY WAKE CATEGORY ===
    if 'wake_cat_1' in master.columns:
        for wake_cat in master['wake_cat_1'].unique():
            if pd.isna(wake_cat):
                continue
            
            subset = master[master['wake_cat_1'] == wake_cat]
            if 'twr_distance_nm' in subset.columns:
                distances = subset['twr_distance_nm'].dropna()
                if len(distances) > 0:
                    stats['by_wake_category'][str(wake_cat)] = {
                        'count': len(subset),
                        'mean_distance': float(distances.mean()),
                        'min_distance': float(distances.min()),
                        'max_distance': float(distances.max()),
                        'p95_distance': float(distances.quantile(0.95)),
                        'std_distance': float(distances.std())
                    }
    
    # Save JSON
    os.makedirs(os.path.dirname(output_json), exist_ok=True)
    with open(output_json, 'w') as f:
        json.dump(stats, f, indent=2)
    print(f"Saved summary statistics to: {output_json}")
    
    # Save CSV (flattened)
    rows = []
    for category, data in stats.items():
        if isinstance(data, dict) and category not in ['total_pairs']:
            for key, values in data.items():
                if isinstance(values, dict):
                    row = {'category': category, 'subcategory': key}
                    row.update(values)
                    rows.append(row)
    
    if rows:
        df_stats = pd.DataFrame(rows)
        df_stats.to_csv(output_csv, index=False)
        print(f"Saved summary statistics to: {output_csv}")
    
    return stats


def plot_distance_distributions(
    master: pd.DataFrame,
    output_dir: str = "Outputs/plots"
) -> None:
    """
    Generate insightful histograms and visualizations for distance distributions.
    
    Args:
        master: Master events DataFrame
        output_dir: Directory to save plots
    """
    os.makedirs(output_dir, exist_ok=True)
    
    # === HISTOGRAM: TWR Distance with Violation Zones ===
    if 'twr_distance_nm' in master.columns:
        fig, ax = plt.subplots(figsize=(12, 6))
        distances = master['twr_distance_nm'].dropna()
        
        # Create histogram
        n, bins, patches = ax.hist(distances, bins=40, edgecolor='black', alpha=0.7, color='steelblue')
        
        # Color code bins by violation zone
        for i, patch in enumerate(patches):
            if bins[i] < 3.0:
                patch.set_facecolor('salmon')  # Violation zone
            else:
                patch.set_facecolor('lightgreen')  # Safe zone
        
        # Add reference lines
        ax.axvline(3.0, color='red', linestyle='--', linewidth=2.5, label='3 NM Minimum (TWR)', zorder=10)
        ax.axvline(distances.median(), color='blue', linestyle=':', linewidth=2, label=f'Median: {distances.median():.2f} NM', zorder=10)
        
        ax.set_xlabel('Separation Distance (NM)', fontsize=13)
        ax.set_ylabel('Number of Flight Pairs', fontsize=13)
        ax.set_title('TWR Separation Distance Distribution\n(Red zone = Violations, Green zone = Compliant)', fontsize=14, fontweight='bold')
        ax.legend(fontsize=11)
        ax.grid(True, alpha=0.3, axis='y')
        
        # Add statistics text box
        stats_text = f'Total Pairs: {len(distances)}\nViolations: {(distances < 3.0).sum()} ({(distances < 3.0).sum()/len(distances)*100:.1f}%)\nMean: {distances.mean():.2f} NM\nStd: {distances.std():.2f} NM'
        ax.text(0.98, 0.97, stats_text, transform=ax.transAxes, fontsize=10,
                verticalalignment='top', horizontalalignment='right',
                bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.8))
        
        plt.tight_layout()
        plt.savefig(os.path.join(output_dir, 'twr_distance_histogram.png'), dpi=150, bbox_inches='tight')
        plt.close()
        print(f"Saved: twr_distance_histogram.png")
    
    # === HISTOGRAM: TMA Distance with Violation Zones ===
    if 'tma_distance_nm' in master.columns:
        fig, ax = plt.subplots(figsize=(12, 6))
        distances = master['tma_distance_nm'].dropna()
        
        if len(distances) > 0:
            # Create histogram with bins aligned so 3.0 NM falls precisely between bins
            # Use bin width of 0.1 NM and ensure bins are aligned to 0.1 NM boundaries
            # This ensures 3.0 NM (which is a multiple of 0.1) falls exactly at a bin edge
            
            min_dist = np.floor(distances.min() * 10) / 10  # Round down to nearest 0.1
            max_dist = np.ceil(distances.max() * 10) / 10   # Round up to nearest 0.1
            
            # Create bins with 0.1 NM width, starting from a multiple of 0.1
            # Ensure we start from a value where 3.0 will be at a bin edge
            # Since bin width is 0.1, and 3.0 is a multiple of 0.1, this will work
            bins = np.arange(min_dist, max_dist + 0.1, 0.1)
            
            n, bins, patches = ax.hist(distances, bins=bins, edgecolor='black', alpha=0.7, color='steelblue')
            
            # Color code bins by violation zone
            for i, patch in enumerate(patches):
                if bins[i] < 3.0:
                    patch.set_facecolor('salmon')  # Violation zone
                else:
                    patch.set_facecolor('lightgreen')  # Safe zone
            
            # Add reference lines
            ax.axvline(3.0, color='red', linestyle='--', linewidth=2.5, label='3 NM Minimum (TMA)', zorder=10)
            ax.axvline(distances.median(), color='blue', linestyle=':', linewidth=2, label=f'Median: {distances.median():.2f} NM', zorder=10)
            
            ax.set_xlabel('Separation Distance (NM)', fontsize=13)
            ax.set_ylabel('Number of Flight Pairs', fontsize=13)
            ax.set_title('TMA Separation Distance Distribution\n(Red zone = Violations, Green zone = Compliant)', fontsize=14, fontweight='bold')
            ax.legend(fontsize=11)
            ax.grid(True, alpha=0.3, axis='y')
            
            # Add statistics text box
            stats_text = f'Total Pairs: {len(distances)}\nViolations: {(distances < 3.0).sum()} ({(distances < 3.0).sum()/len(distances)*100:.1f}%)\nMean: {distances.mean():.2f} NM\nStd: {distances.std():.2f} NM'
            ax.text(0.98, 0.97, stats_text, transform=ax.transAxes, fontsize=10,
                    verticalalignment='top', horizontalalignment='right',
                    bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.8))
            
            plt.tight_layout()
            plt.savefig(os.path.join(output_dir, 'tma_distance_histogram.png'), dpi=150, bbox_inches='tight')
            plt.close()
            print(f"Saved: tma_distance_histogram.png")
    
    # === BAR CHART: Violation Rates by Runway ===
    if 'runway_1' in master.columns and 'radar_violation_twr' in master.columns:
        fig, ax = plt.subplots(figsize=(10, 6))
        
        runway_stats = []
        for runway in master['runway_1'].dropna().unique():
            subset = master[master['runway_1'] == runway]
            total = len(subset)
            twr_violations = subset.get('radar_violation_twr', pd.Series(0)).sum()
            tma_violations = subset.get('radar_violation_tma', pd.Series(0)).sum()
            
            runway_stats.append({
                'Runway': runway,
                'TWR Violation Rate (%)': (twr_violations / total * 100) if total > 0 else 0,
                'TMA Violation Rate (%)': (tma_violations / total * 100) if total > 0 else 0,
                'Total Pairs': total
            })
        
        if runway_stats:
            df_stats = pd.DataFrame(runway_stats)
            x = np.arange(len(df_stats))
            width = 0.35
            
            bars1 = ax.bar(x - width/2, df_stats['TWR Violation Rate (%)'], width, label='TWR', color='coral')
            bars2 = ax.bar(x + width/2, df_stats['TMA Violation Rate (%)'], width, label='TMA', color='skyblue')
            
            ax.set_xlabel('Runway', fontsize=12)
            ax.set_ylabel('Violation Rate (%)', fontsize=12)
            ax.set_title('Separation Violation Rates by Runway', fontsize=14, fontweight='bold')
            ax.set_xticks(x)
            ax.set_xticklabels(df_stats['Runway'])
            ax.legend(fontsize=11)
            ax.grid(True, alpha=0.3, axis='y')
            
            # Add value labels on bars
            for bars in [bars1, bars2]:
                for bar in bars:
                    height = bar.get_height()
                    ax.text(bar.get_x() + bar.get_width()/2., height,
                           f'{height:.1f}%',
                           ha='center', va='bottom', fontsize=9)
            
            plt.tight_layout()
            plt.savefig(os.path.join(output_dir, 'violation_rates_by_runway.png'), dpi=150, bbox_inches='tight')
            plt.close()
            print(f"Saved: violation_rates_by_runway.png")
    
    # === SCATTER: TWR vs TMA Distances ===
    if 'twr_distance_nm' in master.columns and 'tma_distance_nm' in master.columns:
        fig, ax = plt.subplots(figsize=(10, 8))
        
        data = master[['twr_distance_nm', 'tma_distance_nm']].dropna()
        
        if len(data) > 0:
            # Color by violation status
            colors = []
            for _, row in data.iterrows():
                if row['twr_distance_nm'] < 3.0 or row['tma_distance_nm'] < 3.0:
                    colors.append('red')
                else:
                    colors.append('green')
            
            ax.scatter(data['twr_distance_nm'], data['tma_distance_nm'], 
                      c=colors, alpha=0.6, s=50, edgecolors='black', linewidth=0.5)
            
            # Add reference lines
            ax.axvline(3.0, color='red', linestyle='--', linewidth=2, label='TWR Minimum (3 NM)', alpha=0.7)
            ax.axhline(3.0, color='orange', linestyle='--', linewidth=2, label='TMA Minimum (3 NM)', alpha=0.7)
            
            ax.set_xlabel('TWR Separation Distance (NM)', fontsize=12)
            ax.set_ylabel('TMA Separation Distance (NM)', fontsize=12)
            ax.set_title('TWR vs TMA Separation Distances\n(Red = Violation, Green = Compliant)', fontsize=14, fontweight='bold')
            ax.legend(fontsize=10)
            ax.grid(True, alpha=0.3)
            
            plt.tight_layout()
            plt.savefig(os.path.join(output_dir, 'twr_vs_tma_scatter.png'), dpi=150, bbox_inches='tight')
            plt.close()
            print(f"Saved: twr_vs_tma_scatter.png")




def plot_violation_summary(
    master: pd.DataFrame,
    output_dir: str = "Outputs/plots"
) -> None:
    """
    Generate bar charts for violation summaries.
    
    Args:
        master: Master events DataFrame
        output_dir: Directory to save plots
    """
    os.makedirs(output_dir, exist_ok=True)
    
    # === BAR CHART: Violations by Type ===
    violation_cols = {
        'Radar TWR': 'radar_violation_twr',
        'Radar TMA': 'radar_violation_tma',
        'Wake TWR': 'wake_violation_twr',
        'Wake TMA': 'wake_violation_tma',
        'LoA': 'loa_violation'
    }
    
    counts = []
    labels = []
    for label, col in violation_cols.items():
        if col in master.columns:
            counts.append(int(master[col].sum()))
            labels.append(label)
    
    if counts:
        fig, ax = plt.subplots(figsize=(10, 6))
        bars = ax.bar(labels, counts, edgecolor='black', alpha=0.7)
        
        # Color code
        colors = ['#ff6b6b', '#ff8787', '#ffa94d', '#ffb84d', '#4dabf7']
        for bar, color in zip(bars, colors):
            bar.set_color(color)
        
        ax.set_ylabel('Number of Violations', fontsize=12)
        ax.set_title('Violations by Type', fontsize=14)
        ax.grid(True, axis='y', alpha=0.3)
        plt.xticks(rotation=45, ha='right')
        
        # Add value labels on bars
        for bar in bars:
            height = bar.get_height()
            ax.text(bar.get_x() + bar.get_width()/2., height,
                   f'{int(height)}',
                   ha='center', va='bottom', fontsize=10)
        
        plt.tight_layout()
        plt.savefig(os.path.join(output_dir, 'violations_by_type.png'), dpi=150, bbox_inches='tight')
        plt.close()
        print(f"Saved: violations_by_type.png")






def create_dashboard_extract(
    master: pd.DataFrame,
    output_dir: str = "Outputs/dashboard"
) -> None:
    """
    Create simplified, flattened tables for BI tools (PowerBI, Looker Studio).
    
    Generates:
    - fact_violations.csv: One row per pair with all metrics
    - dim_flights.csv: Flight-level dimension table
    - agg_runway_stats.csv: Pre-aggregated runway statistics
    
    Args:
        master: Master events DataFrame
        output_dir: Directory to save dashboard extracts
    """
    os.makedirs(output_dir, exist_ok=True)
    
    # === FACT TABLE: Violations ===
    fact_cols = [
        'callsign_1', 'callsign_2',
        'atot', 'twr_tod', 'tma_tod',
        'twr_distance_nm', 'tma_distance_nm',
        'radar_violation_twr', 'radar_violation_tma',
        'wake_violation_twr', 'wake_violation_tma',
        'loa_violation',
        'wake_cat_1', 'wake_cat_2',
        'engine_type_1', 'engine_type_2',
        'sid_1', 'sid_2',
        'aircraft_model_1', 'aircraft_model_2',
        'runway_1', 'runway_2'
    ]
    
    fact_violations = master[[col for col in fact_cols if col in master.columns]].copy()
    
    # Add derived columns for easier BI filtering
    if 'radar_violation_twr' in fact_violations.columns and 'radar_violation_tma' in fact_violations.columns:
        fact_violations['any_radar_violation'] = (
            fact_violations['radar_violation_twr'] | fact_violations['radar_violation_tma']
        )
    
    if 'wake_violation_twr' in fact_violations.columns and 'wake_violation_tma' in fact_violations.columns:
        fact_violations['any_wake_violation'] = (
            fact_violations['wake_violation_twr'] | fact_violations['wake_violation_tma']
        )
    
    fact_violations.to_csv(os.path.join(output_dir, 'fact_violations.csv'), index=False)
    print(f"Saved: fact_violations.csv ({len(fact_violations)} rows)")
    
    # === AGGREGATED: Runway Statistics ===
    if 'runway_1' in master.columns:
        agg_runway = master.groupby('runway_1').agg({
            'twr_distance_nm': ['count', 'mean', 'std', 'min', 'max'],
            'tma_distance_nm': ['count', 'mean', 'std', 'min', 'max'],
            'radar_violation_twr': 'sum',
            'radar_violation_tma': 'sum',
            'wake_violation_twr': 'sum',
            'wake_violation_tma': 'sum',
            'loa_violation': 'sum'
        }).reset_index()
        
        # Flatten column names
        agg_runway.columns = ['_'.join(col).strip('_') for col in agg_runway.columns.values]
        
        agg_runway.to_csv(os.path.join(output_dir, 'agg_runway_stats.csv'), index=False)
        print(f"Saved: agg_runway_stats.csv ({len(agg_runway)} rows)")
