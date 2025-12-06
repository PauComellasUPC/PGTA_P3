"""
verify_filtering.py - Verify that all scripts produce filtered output
Proyecto 3 - PGTA
"""

import pandas as pd
import os
import sys

def check_file(path, name):
    if not os.path.exists(path):
        print(f"❌ {name}: File not found ({path})")
        return
    
    df = pd.read_csv(path)
    print(f"✅ {name}: Loaded {len(df)} records")
    
    # Check runways if possible
    if 'runway' in df.columns:
        runways = df['runway'].unique()
        print(f"   Runways found: {runways}")
        
        invalid = [r for r in runways if r not in ['LEBL-24L', 'LEBL-06R'] and pd.notna(r)]
        if invalid:
            print(f"   ❌ ERROR: Found invalid runways: {invalid}")
        else:
            print(f"   ✅ Runways valid")
            
    elif 'runway_1' in df.columns: # master_events
        runways = df['runway_1'].unique()
        print(f"   Runways found: {runways}")
        
        invalid = [r for r in runways if r not in ['LEBL-24L', 'LEBL-06R'] and pd.notna(r)]
        if invalid:
            print(f"   ❌ ERROR: Found invalid runways: {invalid}")
        else:
            print(f"   ✅ Runways valid")

def main():
    print("VERIFYING RUNWAY FILTERING (24L & 06R ONLY)")
    print("="*50)
    
    # Check outputs
    check_file("Outputs/violations_analysis.csv", "Violations Analysis")
    check_file("Outputs/turns_analysis.csv", "Turns Analysis")
    check_file("Outputs/ias_analysis.csv", "IAS Analysis")
    check_file("Outputs/noise_monitor_analysis.csv", "Noise Monitor Analysis")
    check_file("Outputs/master_events.csv", "Master Events")
    
    print("\nVerification complete.")

if __name__ == "__main__":
    main()
