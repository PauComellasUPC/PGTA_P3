"""
create_filtered_plots.py - Generate noise monitor plots with geographic filtering
Proyecto 3 - PGTA
"""

import sys
import os
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import constants
from functions.geo_utils import point_in_quadrilateral


def apply_geographic_filter_to_data(df, radar_path="Inputs/P3_04h_08h_with_xy.csv"):
    """
    Apply geographic filter to a dataframe with callsign column.
    Only keeps flights that start within valid runway boundaries.
    """
    if df.empty or 'callsign' not in df.columns:
        return df
    
    print("  Applying geographic filter...")
    
    # Load radar data to check start points
    df_radar = pd.read_csv(radar_path)
    
    # Normalize callsigns - handle both 'Indicativo' and 'callsign' columns
    if 'Indicativo' in df_radar.columns:
        df_radar['callsign_norm'] = df_radar['Indicativo'].astype(str).str.strip().str.upper()
    elif 'callsign' in df_radar.columns:
        df_radar['callsign_norm'] = df_radar['callsign'].astype(str).str.strip().str.upper()
    else:
        print("  Warning: No callsign column found in radar data")
        return df
    
    # Get first point for each flight
    valid_callsigns_geo = set()
    for callsign in df_radar['callsign_norm'].unique():
        flight_data = df_radar[df_radar['callsign_norm'] == callsign].sort_values('Time')
        if len(flight_data) > 0:
            first_point = flight_data.iloc[0]
            if 'LAT' in first_point and 'LON' in first_point:
                lat = first_point['LAT']
                lon = first_point['LON']
                
                # Check if start point is within valid geographic boundaries
                if point_in_quadrilateral(lat, lon, constants.VALID_START_SQUARE_CORNERS):
                    valid_callsigns_geo.add(callsign)
    
    # Filter data
    df_filtered = df[df['callsign'].isin(valid_callsigns_geo)].copy()
    print(f"  After geographic filter: {len(df_filtered)} flights (from {len(df)})")
    
    return df_filtered


def create_noise_distance_histogram(output_dir="Outputs/plots"):
    """
    Create histogram of minimum distances to noise monitor with geographic filtering.
    Shows distribution of distances for geographically filtered flights.
    """
    print("\n[1/2] Creating noise distance histogram...")
    
    # Load noise data
    noise_path = "Outputs/noise_monitor_analysis.csv"
    if not os.path.exists(noise_path):
        print(f"  Error: {noise_path} not found")
        return
    
    df_noise = pd.read_csv(noise_path)
    print(f"  Loaded {len(df_noise)} noise records")
    
    # Apply geographic filter
    df_noise_filtered = apply_geographic_filter_to_data(df_noise)
    
    if df_noise_filtered.empty:
        print("  No data after filtering")
        return
    
    # Create histogram
    fig, ax = plt.subplots(figsize=(12, 7))
    
    distances = df_noise_filtered['min_dist_NM'].dropna()
    
    # Create histogram with 0.1 NM bins
    min_dist = np.floor(distances.min() * 10) / 10
    max_dist = np.ceil(distances.max() * 10) / 10
    bins = np.arange(min_dist, max_dist + 0.1, 0.1)
    
    n, bins, patches = ax.hist(distances, bins=bins, edgecolor='black', alpha=0.7, color='steelblue')
    
    # Add median line
    median_dist = distances.median()
    ax.axvline(median_dist, color='blue', linestyle=':', linewidth=2, 
               label=f'Median: {median_dist:.3f} NM', zorder=10)
    
    # Labels and title
    ax.set_xlabel('Minimum Distance to Noise Monitor (NM)', fontsize=13, fontweight='bold')
    ax.set_ylabel('Number of Flights', fontsize=13, fontweight='bold')
    ax.set_title('Noise Monitor Distance Distribution (RWY 24L)\nWith Geographic Filtering', 
                 fontsize=14, fontweight='bold')
    ax.legend(fontsize=11)
    ax.grid(True, alpha=0.3, axis='y')
    
    # Add statistics text box
    stats_text = f'Total Flights: {len(distances)}\nMean: {distances.mean():.3f} NM\nMin: {distances.min():.3f} NM\nMax: {distances.max():.3f} NM'
    ax.text(0.98, 0.97, stats_text, transform=ax.transAxes, fontsize=10,
            verticalalignment='top', horizontalalignment='right',
            bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.8))
    
    # Save
    os.makedirs(output_dir, exist_ok=True)
    output_path = os.path.join(output_dir, 'noise_distance_histogram.png')
    plt.tight_layout()
    plt.savefig(output_path, dpi=150, bbox_inches='tight')
    plt.close()
    
    print(f"  Saved: {output_path}")


def create_noise_distance_distribution(output_dir="Outputs/plots"):
    """
    Create distribution plot (histogram + KDE) of minimum distances to noise monitor.
    Shows statistical distribution with geographic filtering applied.
    """
    print("\n[2/2] Creating noise distance distribution plot...")
    
    # Load noise data
    noise_path = "Outputs/noise_monitor_analysis.csv"
    
    if not os.path.exists(noise_path):
        print(f"  Error: {noise_path} not found")
        return
    
    df_noise = pd.read_csv(noise_path)
    
    # Apply geographic filter
    df_noise_filtered = apply_geographic_filter_to_data(df_noise)
    
    if df_noise_filtered.empty:
        print("  No data after filtering")
        return
    
    # Create figure
    fig, ax = plt.subplots(figsize=(10, 7))
    
    distances = df_noise_filtered['min_dist_NM'].dropna()
    
    # Plot: Overall distribution with percentiles
    ax.hist(distances, bins=30, edgecolor='black', alpha=0.6, color='steelblue', density=True)
    
    # Add KDE (kernel density estimate)
    from scipy import stats
    kde = stats.gaussian_kde(distances)
    x_range = np.linspace(distances.min(), distances.max(), 200)
    ax.plot(x_range, kde(x_range), 'r-', linewidth=2, label='Density Curve')
    
    # Add percentile lines
    p25 = distances.quantile(0.25)
    p50 = distances.quantile(0.50)
    p75 = distances.quantile(0.75)
    
    ax.axvline(p25, color='orange', linestyle=':', linewidth=1.5, label=f'P25: {p25:.3f} NM', alpha=0.7)
    ax.axvline(p50, color='blue', linestyle='--', linewidth=2, label=f'Median: {p50:.3f} NM')
    ax.axvline(p75, color='green', linestyle=':', linewidth=1.5, label=f'P75: {p75:.3f} NM', alpha=0.7)
    
    ax.set_xlabel('Minimum Distance to Monitor (NM)', fontsize=12, fontweight='bold')
    ax.set_ylabel('Density', fontsize=12, fontweight='bold')
    ax.set_title('Minimum Distance to Noise Monitor - Statistical Distribution (RWY 24L)\nWith Geographic Filtering', 
                 fontsize=14, fontweight='bold')
    ax.legend(fontsize=10)
    ax.grid(True, alpha=0.3, axis='y')
    
    # Save
    os.makedirs(output_dir, exist_ok=True)
    output_path = os.path.join(output_dir, 'noise_distance_distribution.png')
    plt.tight_layout()
    plt.savefig(output_path, dpi=150, bbox_inches='tight')
    plt.close()
    
    print(f"  Saved: {output_path}")


def create_noise_compliance_bar(output_dir="Outputs/plots"):
    """
    Create bar chart showing noise compliance statistics with geographic filtering.
    Shows number of flights within different distance thresholds to noise monitor.
    """
    print("\n[3/3] Creating noise compliance bar chart...")
    
    # Load noise data
    noise_path = "Outputs/noise_monitor_analysis.csv"
    if not os.path.exists(noise_path):
        print(f"  Error: {noise_path} not found")
        return
    
    df_noise = pd.read_csv(noise_path)
    print(f"  Loaded {len(df_noise)} noise records")
    
    # Apply geographic filter
    df_noise_filtered = apply_geographic_filter_to_data(df_noise)
    
    if df_noise_filtered.empty:
        print("  No data after filtering")
        return
    
    # Create compliance categories
    distances = df_noise_filtered['min_dist_NM'].dropna()
    
    # Define thresholds
    thresholds = [0.5, 1.0, 1.5, 2.0]
    categories = ['< 0.5 NM', '0.5-1.0 NM', '1.0-1.5 NM', '1.5-2.0 NM', '≥ 2.0 NM']
    counts = []
    
    # Count flights in each category
    counts.append((distances < 0.5).sum())
    counts.append(((distances >= 0.5) & (distances < 1.0)).sum())
    counts.append(((distances >= 1.0) & (distances < 1.5)).sum())
    counts.append(((distances >= 1.5) & (distances < 2.0)).sum())
    counts.append((distances >= 2.0).sum())
    
    # Create bar chart
    fig, ax = plt.subplots(figsize=(12, 7))
    
    # Define colors (red for close, yellow for medium, green for far)
    colors = ['#e74c3c', '#f39c12', '#f1c40f', '#2ecc71', '#27ae60']
    
    bars = ax.bar(categories, counts, color=colors, edgecolor='black', linewidth=1.5, alpha=0.8)
    
    # Add value labels on bars
    for bar, count in zip(bars, counts):
        height = bar.get_height()
        percentage = (count / len(distances)) * 100
        ax.text(bar.get_x() + bar.get_width()/2., height,
                f'{count}\n({percentage:.1f}%)',
                ha='center', va='bottom', fontsize=11, fontweight='bold')
    
    # Labels and title
    ax.set_xlabel('Distance to Noise Monitor', fontsize=13, fontweight='bold')
    ax.set_ylabel('Number of Flights', fontsize=13, fontweight='bold')
    ax.set_title('Noise Monitor Compliance Distribution (RWY 24L)\nWith Geographic Filtering', 
                 fontsize=14, fontweight='bold')
    ax.legend(fontsize=10)
    ax.grid(True, alpha=0.3, axis='y')
    
    # Add statistics text box
    stats_text = f'Total Flights: {len(distances)}\nMean: {distances.mean():.3f} NM\nMedian: {distances.median():.3f} NM'
    ax.text(0.98, 0.97, stats_text, transform=ax.transAxes, fontsize=10,
            verticalalignment='top', horizontalalignment='right',
            bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.8))
    
    # Save
    os.makedirs(output_dir, exist_ok=True)
    output_path = os.path.join(output_dir, 'noise_compliance_bar.png')
    plt.tight_layout()
    plt.savefig(output_path, dpi=150, bbox_inches='tight')
    plt.close()
    
    print(f"  Saved: {output_path}")


def main():
    print("="*80)
    print("CREATING NOISE MONITOR VISUALIZATIONS")
    print("="*80)
    print("Note: Only geographically filtered flights (same as interactive map)")
    
    create_noise_distance_histogram()
    create_noise_distance_distribution()
    create_noise_compliance_bar()
    
    print("\n" + "="*80)
    print("VISUALIZATION GENERATION COMPLETE")
    print("="*80)
    print("\nGenerated files:")
    print("  - Outputs/plots/noise_distance_histogram.png")
    print("  - Outputs/plots/noise_distance_distribution.png")
    print("  - Outputs/plots/noise_compliance_bar.png")
    print()


if __name__ == "__main__":
    main()
