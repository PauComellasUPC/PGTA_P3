"""
Verify that duplicate callsigns are being split correctly
"""
from functions.data_loader import load_and_filter_data

print("Loading data...")
df_radar, df_plan = load_and_filter_data(verbose=False)

print("\n" + "="*80)
print("DUPLICATE FLIGHT VERIFICATION")
print("="*80)

# Check for flights with _1, _2 suffixes (these are the split ones)
split_flights = df_plan[df_plan['callsign_norm'].str.contains('_\d+$', regex=True)]

if len(split_flights) > 0:
    print(f"\nFound {len(split_flights)} split flight instances:")
    print("\nSplit flights by callsign:")
    
    for original_callsign in split_flights['callsign_original'].unique():
        instances = split_flights[split_flights['callsign_original'] == original_callsign]
        print(f"\n  {original_callsign}:")
        for _, row in instances.iterrows():
            print(f"    - {row['callsign_norm']}: Runway {row['PistaDesp']}")
else:
    print("\nNo duplicate flights found (all callsigns are unique)")

print("\n" + "="*80)
