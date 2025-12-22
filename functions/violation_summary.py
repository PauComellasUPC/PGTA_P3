"""
violation_summary.py - Statistical summary of separation violations
Proyecto 3 - PGTA
"""

import pandas as pd
import numpy as np
from typing import Dict, Any

def summarize_violations(output_csv_path: str) -> Dict[str, Any]:
    """
    Generate comprehensive statistics from violation analysis CSV.
    
    Args:
        output_csv_path: Path to CSV file with violation analysis results
        
    Returns:
        Dictionary with statistics including:
        - Percentages of violations by type
        - Mean, p95, std of distances by zone
        - Per-runway statistics
        - Detailed violation counts
    """
    
    # Load data
    df = pd.read_csv(output_csv_path)
    
    if len(df) == 0:
        print("No data found in CSV")
        return {}
    
    # Initialize statistics dictionary
    stats = {
        'total_pairs': len(df),
        'by_zone': {},
        'by_runway': {},
        'by_violation_type': {},
        'overall': {}
    }
    
    # === OVERALL STATISTICS ===
    
    # Distance statistics for TWR
    if 'distance_twr_nm' in df.columns:
        twr_distances = df['distance_twr_nm'].dropna()
        stats['overall']['twr'] = {
            'count': len(twr_distances),
            'mean_nm': float(twr_distances.mean()) if len(twr_distances) > 0 else 0,
            'p95_nm': float(twr_distances.quantile(0.95)) if len(twr_distances) > 0 else 0,
            'std_nm': float(twr_distances.std()) if len(twr_distances) > 0 else 0,
            'min_nm': float(twr_distances.min()) if len(twr_distances) > 0 else 0,
            'max_nm': float(twr_distances.max()) if len(twr_distances) > 0 else 0,
        }
    
    # Distance statistics for TMA
    if 'distance_tma_nm' in df.columns:
        tma_distances = df['distance_tma_nm'].dropna()
        stats['overall']['tma'] = {
            'count': len(tma_distances),
            'mean_nm': float(tma_distances.mean()) if len(tma_distances) > 0 else 0,
            'p95_nm': float(tma_distances.quantile(0.95)) if len(tma_distances) > 0 else 0,
            'std_nm': float(tma_distances.std()) if len(tma_distances) > 0 else 0,
            'min_nm': float(tma_distances.min()) if len(tma_distances) > 0 else 0,
            'max_nm': float(tma_distances.max()) if len(tma_distances) > 0 else 0,
        }
    
    # === VIOLATION COUNTS ===
    
    violation_cols = {
        'radar_twr': 'violation_radar_twr',
        'radar_tma': 'violation_radar_tma',
        'wake_twr': 'violation_wake_twr',
        'wake_tma': 'violation_wake_tma',
        'loa': 'violation_loa'
    }
    
    for vtype, col in violation_cols.items():
        if col in df.columns:
            count = int(df[col].sum())
            pct = (count / len(df) * 100) if len(df) > 0 else 0
            stats['by_violation_type'][vtype] = {
                'count': count,
                'percentage': round(pct, 2)
            }
    
    # === PER-RUNWAY STATISTICS ===
    
    if 'runway_preceding' in df.columns:
        for runway in df['runway_preceding'].unique():
            if pd.isna(runway):
                continue
                
            runway_df = df[df['runway_preceding'] == runway]
            
            runway_stats = {
                'total_pairs': len(runway_df),
                'violations': {}
            }
            
            # Count violations by type for this runway
            for vtype, col in violation_cols.items():
                if col in runway_df.columns:
                    count = int(runway_df[col].sum())
                    pct = (count / len(runway_df) * 100) if len(runway_df) > 0 else 0
                    runway_stats['violations'][vtype] = {
                        'count': count,
                        'percentage': round(pct, 2)
                    }
            
            # Distance statistics for this runway
            if 'distance_twr_nm' in runway_df.columns:
                twr_dist = runway_df['distance_twr_nm'].dropna()
                if len(twr_dist) > 0:
                    runway_stats['twr_distances'] = {
                        'mean_nm': float(twr_dist.mean()),
                        'p95_nm': float(twr_dist.quantile(0.95)),
                        'std_nm': float(twr_dist.std()),
                        'min_nm': float(twr_dist.min())
                    }
            
            if 'distance_tma_nm' in runway_df.columns:
                tma_dist = runway_df['distance_tma_nm'].dropna()
                if len(tma_dist) > 0:
                    runway_stats['tma_distances'] = {
                        'mean_nm': float(tma_dist.mean()),
                        'p95_nm': float(tma_dist.quantile(0.95)),
                        'std_nm': float(tma_dist.std()),
                        'min_nm': float(tma_dist.min())
                    }
            
            stats['by_runway'][str(runway)] = runway_stats
    
    # === SECTION SPECIFIC STATISTICS ===
    
    total_pairs = stats['total_pairs']
    
    # TWR Section
    twr_pairs_count = 0
    twr_violations_count = 0
    if 'distance_twr_nm' in df.columns:
        twr_pairs_count = len(df['distance_twr_nm'].dropna())
        
        # Count violations in TWR (Radar OR Wake OR LoA)
        twr_violation_mask = pd.Series(False, index=df.index)
        if 'violation_radar_twr' in df.columns:
            twr_violation_mask |= df['violation_radar_twr'].fillna(False)
        if 'violation_wake_twr' in df.columns:
            twr_violation_mask |= df['violation_wake_twr'].fillna(False)
        if 'violation_loa' in df.columns:
            twr_violation_mask |= df['violation_loa'].fillna(False)
            
        # Only count violations where we actually have TWR data
        twr_violations_count = df[twr_violation_mask & df['distance_twr_nm'].notna()].shape[0]
        
    stats['section_twr'] = {
        'pairs': twr_pairs_count,
        'violations': twr_violations_count,
        'percentage': (twr_violations_count / total_pairs * 100) if total_pairs > 0 else 0
    }

    # TMA Section
    tma_pairs_count = 0
    tma_violations_count = 0
    if 'distance_tma_nm' in df.columns:
        tma_pairs_count = len(df['distance_tma_nm'].dropna())
        
        # Count violations in TMA (Radar OR Wake)
        tma_violation_mask = pd.Series(False, index=df.index)
        if 'violation_radar_tma' in df.columns:
            tma_violation_mask |= df['violation_radar_tma'].fillna(False)
        if 'violation_wake_tma' in df.columns:
            tma_violation_mask |= df['violation_wake_tma'].fillna(False)
            
        # Only count violations where we actually have TMA data
        tma_violations_count = df[tma_violation_mask & df['distance_tma_nm'].notna()].shape[0]
        
    stats['section_tma'] = {
        'pairs': tma_pairs_count,
        'violations': tma_violations_count,
        'percentage': (tma_violations_count / total_pairs * 100) if total_pairs > 0 else 0
    }

    # === PRINT SUMMARY ===
    
    print("\n" + "="*80)
    print("VIOLATION ANALYSIS SUMMARY")
    print("="*80)
    
    print(f"\nTotal flight pairs analyzed: {stats['total_pairs']}")
    
    # Section Summary (Requested Format)
    print(f"\n--- SECTION SUMMARY ---")
    print(f"TWR Section:")
    print(f"  Pairs analyzed: {stats['section_twr']['pairs']}")
    print(f"  Violations found: {stats['section_twr']['violations']}")
    print(f"  Percentage (of total pairs): {stats['section_twr']['percentage']:.2f}%")
    
    print(f"\nTMA Section:")
    print(f"  Pairs analyzed: {stats['section_tma']['pairs']}")
    print(f"  Violations found: {stats['section_tma']['violations']}")
    print(f"  Percentage (of total pairs): {stats['section_tma']['percentage']:.2f}%")

    # Overall distances
    if 'twr' in stats['overall']:
        print(f"\n--- TWR Distance Statistics ---")
        twr = stats['overall']['twr']
        print(f"  Pairs with TWR data: {twr['count']}")
        print(f"  Mean distance: {twr['mean_nm']:.2f} NM")
        print(f"  P95 distance: {twr['p95_nm']:.2f} NM")
        print(f"  Std deviation: {twr['std_nm']:.2f} NM")
        print(f"  Min distance: {twr['min_nm']:.2f} NM")
    
    if 'tma' in stats['overall']:
        print(f"\n--- TMA Zone Statistics ---")
        tma = stats['overall']['tma']
        print(f"  Pairs with TMA data: {tma['count']}")
        print(f"  Mean distance: {tma['mean_nm']:.2f} NM")
        print(f"  P95 distance: {tma['p95_nm']:.2f} NM")
        print(f"  Std deviation: {tma['std_nm']:.2f} NM")
        print(f"  Min distance: {tma['min_nm']:.2f} NM")
    
    # Violations by type
    print(f"\n--- Violations by Type ---")
    for vtype, data in stats['by_violation_type'].items():
        print(f"  {vtype}: {data['count']} ({data['percentage']:.1f}%)")
    
    # Per-runway summary
    if stats['by_runway']:
        print(f"\n--- Per-Runway Summary ---")
        for runway, rdata in stats['by_runway'].items():
            print(f"\n  {runway}:")
            print(f"    Total pairs: {rdata['total_pairs']}")
            if 'violations' in rdata:
                for vtype, vdata in rdata['violations'].items():
                    if vdata['count'] > 0:
                        print(f"      {vtype}: {vdata['count']} ({vdata['percentage']:.1f}%)")
    
    print("="*80)
    
    return stats


def export_summary_to_file(stats: Dict[str, Any], output_path: str):
    """
    Export summary statistics to a text file.
    
    Args:
        stats: Statistics dictionary from summarize_violations()
        output_path: Path to output text file
    """
    with open(output_path, 'w') as f:
        f.write("="*80 + "\n")
        f.write("VIOLATION ANALYSIS SUMMARY\n")
        f.write("="*80 + "\n\n")
        
        f.write(f"Total flight pairs analyzed: {stats.get('total_pairs', 0)}\n")
        
        # Section Summary
        if 'section_twr' in stats:
            f.write(f"\n--- SECTION SUMMARY ---\n")
            f.write(f"TWR Section:\n")
            f.write(f"  Pairs analyzed: {stats['section_twr']['pairs']}\n")
            f.write(f"  Violations found: {stats['section_twr']['violations']}\n")
            f.write(f"  Percentage (of total pairs): {stats['section_twr']['percentage']:.2f}%\n")
            
        if 'section_tma' in stats:
            f.write(f"\nTMA Section:\n")
            f.write(f"  Pairs analyzed: {stats['section_tma']['pairs']}\n")
            f.write(f"  Violations found: {stats['section_tma']['violations']}\n")
            f.write(f"  Percentage (of total pairs): {stats['section_tma']['percentage']:.2f}%\n")
        
        # Overall distances
        if 'twr' in stats.get('overall', {}):
            f.write(f"\n--- TWR Distance Statistics ---\n")
            twr = stats['overall']['twr']
            f.write(f"  Pairs with TWR data: {twr['count']}\n")
            f.write(f"  Mean distance: {twr['mean_nm']:.2f} NM\n")
            f.write(f"  P95 distance: {twr['p95_nm']:.2f} NM\n")
            f.write(f"  Std deviation: {twr['std_nm']:.2f} NM\n")
            f.write(f"  Min distance: {twr['min_nm']:.2f} NM\n")
        
        if 'tma' in stats.get('overall', {}):
            f.write(f"\n--- TMA Zone Statistics ---\n")
            tma = stats['overall']['tma']
            f.write(f"  Pairs with TMA data: {tma['count']}\n")
            f.write(f"  Mean distance: {tma['mean_nm']:.2f} NM\n")
            f.write(f"  P95 distance: {tma['p95_nm']:.2f} NM\n")
            f.write(f"  Std deviation: {tma['std_nm']:.2f} NM\n")
            f.write(f"  Min distance: {tma['min_nm']:.2f} NM\n")
        
        # Violations by type
        f.write(f"\n--- Violations by Type ---\n")
        for vtype, data in stats.get('by_violation_type', {}).items():
            f.write(f"  {vtype}: {data['count']} ({data['percentage']:.1f}%)\n")
        
        # Per-runway summary
        if stats.get('by_runway'):
            f.write(f"\n--- Per-Runway Summary ---\n")
            for runway, rdata in stats['by_runway'].items():
                f.write(f"\n  {runway}:\n")
                f.write(f"    Total pairs: {rdata['total_pairs']}\n")
                if 'violations' in rdata:
                    for vtype, vdata in rdata['violations'].items():
                        if vdata['count'] > 0:
                            f.write(f"      {vtype}: {vdata['count']} ({vdata['percentage']:.1f}%)\n")
        
        f.write("="*80 + "\n")
    
    print(f"\nSummary exported to: {output_path}")
