"""
Verify that duplicate callsigns are correctly filtered by runway
"""
from functions.data_loader import load_and_filter_data
import pandas as pd

print("Loading data with verbose output...")
df_radar, df_plan = load_and_filter_data(verbose=True)

print("\n" + "="*80)
print("DUPLICATE CALLSIGN RUNWAY FILTERING VERIFICATION")
print("="*80)

# Check for flights with _1, _2 suffixes (split flights)
split_flights = df_plan[df_plan['callsign_norm'].str.contains('_\d+$', regex=True)]

if len(split_flights) > 0:
    print(f"\nFound {len(split_flights)} split flight instances (after runway filtering):")
    
    # Group by original callsign
    if 'callsign_original' in split_flights.columns:
        for original_callsign in split_flights['callsign_original'].unique():
            instances = split_flights[split_flights['callsign_original'] == original_callsign]
            print(f"\n  {original_callsign}: {len(instances)} instance(s) kept")
            for _, row in instances.iterrows():
                print(f"    - {row['callsign_norm']}: Runway {row['PistaDesp']}")
    else:
        print("\n  Note: callsign_original column not found")
        for _, row in split_flights.iterrows():
            print(f"    - {row['callsign_norm']}: Runway {row['PistaDesp']}")
else:
    print("\nNo split flights found (all callsigns are unique after filtering)")

# Specifically check for ICC03
print("\n" + "="*80)
print("ICC03 CHECK:")
print("="*80)
icc03_flights = df_plan[df_plan['callsign_norm'].str.contains('ICC03', case=False, na=False)]
if len(icc03_flights) > 0:
    print(f"\nFound {len(icc03_flights)} ICC03 flight(s) in filtered data:")
    for _, row in icc03_flights.iterrows():
        print(f"  - {row['callsign_norm']}: Runway {row['PistaDesp']}")
else:
    print("\nNo ICC03 flights found in filtered data (correctly excluded)")

print("\n" + "="*80)
