"""
Convert dashboard CSV files to Excel (XLSX) format
"""
import pandas as pd
import os
import glob

def main():
    print("="*80)
    print("CONVERTING CSV TO XLSX")
    print("="*80)
    
    # Define directories to scan
    dirs_to_scan = [
        "Outputs/dashboard",
        "Outputs"
    ]
    
    # Specific files mentioned in dashboard or important ones
    target_files = [
        "Outputs/dashboard/fact_violations.csv",
        "Outputs/dashboard/agg_runway_stats.csv",
        "Outputs/master_events.csv",
        "Outputs/summary_statistics.csv",
        "Outputs/violations_analysis.csv",
        "Outputs/turns_analysis.csv",
        "Outputs/ias_analysis.csv",
        "Outputs/noise_monitor_analysis.csv"
    ]
    
    converted_count = 0
    
    for csv_path in target_files:
        if os.path.exists(csv_path):
            try:
                # Read CSV
                df = pd.read_csv(csv_path)
                
                # Define output path
                xlsx_path = csv_path.replace('.csv', '.xlsx')
                
                # Write to Excel
                df.to_excel(xlsx_path, index=False)
                print(f"  Converted: {csv_path} -> {xlsx_path}")
                converted_count += 1
            except Exception as e:
                print(f"  Error converting {csv_path}: {e}")
        else:
            # Try finding it if it's just a filename
            pass
            
    print(f"\nSuccessfully converted {converted_count} files to XLSX.")

if __name__ == "__main__":
    main()
