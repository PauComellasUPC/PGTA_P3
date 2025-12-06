"""
generate_reports.py - Generate consolidated reports and visualizations
Proyecto 3 - PGTA
"""

import sys
import os

# Add project root to sys.path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from functions.reporting import (
    load_pipeline_outputs,
    create_master_events,
    generate_summary_statistics,
    plot_distance_distributions,
    plot_violation_summary,
    create_dashboard_extract
)


def main():
    print("="*80)
    print("CONSOLIDATED REPORTING - P3 PIPELINE")
    print("="*80)
    
    # === STEP 1: LOAD ALL OUTPUTS ===
    print("\n[1/6] Loading pipeline outputs...")
    data = load_pipeline_outputs()
    
    if not data:
        print("Error: No data loaded. Exiting.")
        return
    
    # === STEP 2: CREATE MASTER EVENTS ===
    print("\n[2/6] Creating master_events.csv...")
    master = create_master_events(data)
    
    if master.empty:
        print("Error: Could not create master events. Exiting.")
        return
    
    # Save master events
    output_master = "Outputs/master_events.csv"
    os.makedirs(os.path.dirname(output_master), exist_ok=True)
    master.to_csv(output_master, index=False)
    print(f"  Saved master_events.csv: {len(master)} pairs")
    print(f"  Columns: {len(master.columns)}")
    
    # === STEP 3: GENERATE SUMMARY STATISTICS ===
    print("\n[3/6] Generating summary statistics...")
    stats = generate_summary_statistics(master)
    
    print(f"\n  Summary highlights:")
    print(f"    Total pairs analyzed: {stats.get('total_pairs', 0)}")
    
    if 'by_zone' in stats:
        twr_stats = stats['by_zone'].get('TWR', {})
        tma_stats = stats['by_zone'].get('TMA', {})
        print(f"    TWR violations: {twr_stats.get('radar_violations', 0)} ({twr_stats.get('violation_pct', 0):.1f}%)")
        print(f"    TMA violations: {tma_stats.get('radar_violations', 0)} ({tma_stats.get('violation_pct', 0):.1f}%)")
    
    # === STEP 4: GENERATE DISTANCE PLOTS ===
    print("\n[4/6] Generating distance distribution plots...")
    plot_distance_distributions(master)
    
    # === STEP 5: GENERATE VIOLATION PLOTS ===
    print("\n[5/6] Generating violation summary plots...")
    plot_violation_summary(master)
    
    # === STEP 6: CREATE DASHBOARD EXTRACTS ===
    print("\n[6/6] Creating dashboard extracts for BI tools...")
    create_dashboard_extract(master)
    
    print("\n" + "="*80)
    print("REPORTING COMPLETE")
    print("="*80)
    print("\nGenerated files:")
    print("  - Outputs/master_events.csv")
    print("  - Outputs/summary_statistics.json")
    print("  - Outputs/summary_statistics.csv")
    print("  - Outputs/plots/*.png")
    print("  - Outputs/dashboard/fact_violations.csv")
    print("  - Outputs/dashboard/agg_runway_stats.csv")
    print()


if __name__ == "__main__":
    main()
