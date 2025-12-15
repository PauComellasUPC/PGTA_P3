import pandas as pd
import re

def clean_waypoint_name(sid_value):
    # Extracts 'OLOXO' from 'OLOXO-C' or 'OLOXO-R'
    # Assuming format is NAME-SUFFIX
    return sid_value.split('-')[0] if isinstance(sid_value, str) else str(sid_value)

def get_potential_waypoints(route_str):
    # Extract uppercase strings of 3-5 chars that might be waypoints
    # Handles: 'DCT DR24LB', '012(DIPES)', 'OSPOK'
    if not isinstance(route_str, str):
        return []
    
    # 1. Matches (WAYPT) -> DIPES
    in_parens = re.findall(r'\(([A-Z]+)\)', route_str)
    
    # 2. Matches standalone words (approximate)
    # Filter out DCT, numbers, etc later
    tokens = route_str.replace('DCT', ' ').split()
    cleaned = []
    for t in tokens:
        # standard clean
        t = re.sub(r'[^A-Z]', '', t)
        if len(t) >= 3:
            cleaned.append(t)
            
    return set(in_parens + cleaned)

def test_sids():
    print("Loading tables...")
    df_plan = pd.read_excel("Inputs/P3_DEP_LEBL.xlsx")
    sid_24l = pd.read_excel("Inputs/Tabla_misma_SID_24L.xlsx")
    sid_06r = pd.read_excel("Inputs/Tabla_misma_SID_06R.xlsx")
    
    # Flatten SID tables to simple dictionary: { 'OLOXO': 'OLOXO-C', ... }
    # Only if the waypoint name is unique across the table?
    
    # Let's inspect unique values in tables
    sids_24 = set()
    for col in sid_24l.columns:
        sids_24.update(sid_24l[col].dropna().tolist())
    
    sids_06 = set()
    for col in sid_06r.columns:
        sids_06.update(sid_06r[col].dropna().tolist())
        
    print(f"SIDs found in 24L table: {sorted(list(sids_24))[:5]}...")
    print(f"SIDs found in 06R table: {sorted(list(sids_06))[:5]}...")

    # Build lookup map: Waypoint -> Full SID Name
    # We assume Waypoint is the prefix before '-'
    wp_map_24 = {clean_waypoint_name(s): s for s in sids_24}
    wp_map_06 = {clean_waypoint_name(s): s for s in sids_06}
    
    print("\nLookup Map 24L Sample:", list(wp_map_24.items())[:5])
    
    # Test on rows with missing SID
    missing_mask = (df_plan['ProcDesp'] == '-') | (df_plan['ProcDesp'].isna())
    missing_df = df_plan[missing_mask].head(10)
    
    print(f"\nAnalyzing {len(missing_df)} rows with missing SID...")
    
    for idx, row in missing_df.iterrows():
        rwy = row['PistaDesp']
        route = row['RutaSACTA']
        
        lookup = wp_map_24 if rwy == 'LEBL-24L' else wp_map_06
        possible_wps = get_potential_waypoints(route)
        
        found_sid = None
        matching_wp = None
        
        for wp in possible_wps:
            if wp in lookup:
                found_sid = lookup[wp]
                matching_wp = wp
                break
        
        print(f"Row {idx} ({rwy}): Route has {list(possible_wps)[:5]}... -> Match: {found_sid} (from {matching_wp})")

if __name__ == "__main__":
    test_sids()
