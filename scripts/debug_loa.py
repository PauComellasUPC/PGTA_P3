
import pandas as pd
import sys

def analyze():
    try:
        df = pd.read_csv("Outputs/violations_analysis.csv")
    except FileNotFoundError:
        print("Outputs/violations_analysis.csv not found")
        return

    print(f"Total pairs: {len(df)}")
    loa_violations = df[df['violation_loa'] == True]
    print(f"LoA Violations: {len(loa_violations)}")
    
    if len(loa_violations) > 0:
        print("\nSample LoA Violations:")
        # Show pertinent columns
        cols = ['callsign_preceding', 'callsign_following', 'distance_twr_nm', 'loa_min_required_nm', 'violation_loa', 'runway_preceding']
        print(loa_violations[cols].head(10).to_string())
        
        # Check min/max of TWR distance for violations
        print("\nStatistics for LoA Violations (TWR Distance):")
        print(loa_violations['distance_twr_nm'].describe())
        
        # Check if any have distance < 0.5 NM (which would be weird if cutoff is 0.5)
        # But distance is between planes. 2.35 is > 0.5.
        
    else:
        print("No LoA violations found.")

if __name__ == "__main__":
    analyze()
