
import sys
import os
import pandas as pd
import numpy as np

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import constants
from functions.data_loader import load_and_filter_data

def main():
    print("DEBUGGING TIMES FOR DICMD")
    
    radar_path = "Inputs/P3_04h_08h_with_xy.csv"
    plan_path = "Inputs/P3_DEP_LEBL.xlsx"
    
    df, df_plan = load_and_filter_data(radar_path, plan_path)
    
    # Prepare radar times exactly like analyze_ias.py
    col_map = {'Time': 'time_str'}
    df = df.rename(columns={k: v for k, v in col_map.items() if k in df.columns})
    
    if 'time_str' in df.columns:
        df['time_str'] = df['time_str'].astype(str)
        df = df[df['time_str'] != 'nan']
        df['time_str'] = df['time_str'].str.replace(r':(\d{3})$', r'.\1', regex=True)
        df['timestamp'] = pd.to_datetime('2000-01-01 ' + df['time_str'], errors='coerce')
        df = df.dropna(subset=['timestamp'])
    
    callsign = 'DICMD'
    # Need to match exact callsign in df (might be DICMD_1 etc)
    matches = [c for c in df['callsign'].unique() if 'DICMD' in str(c)]
    print(f"Found matches for DICMD: {matches}")
    
    for c in matches:
        print(f"\nAnalyzing {c}...")
        group = df[df['callsign'] == c]
        time_min = group['timestamp'].min()
        time_max = group['timestamp'].max()
        print(f"  Radar Time Range: {time_min} to {time_max}")
        print(f"  Points: {len(group)}")
        
        # Plan info
        # Match using base callsign logic or just Indicativo if in df_plan
        # df_plan has 'Indicativo'
        plan_row = df_plan[df_plan['Indicativo'] == 'DICMD']
        if len(plan_row) > 0:
            atot_val = plan_row.iloc[0].get('ATOT', 'N/A')
            print(f"  Plan ATOT Raw: {atot_val} (Type: {type(atot_val)})")
            
            # Simulate parsing
            try:
                base_date = pd.Timestamp('2000-01-01')
                time_despegue = None
                
                if hasattr(atot_val, 'total_seconds'): # Timedelta
                    time_despegue = base_date + atot_val
                elif isinstance(atot_val, pd.Timestamp): # Timestamp
                     # If it has date 1900, replace
                     time_despegue = atot_val.replace(year=2000, month=1, day=1)
                elif isinstance(atot_val, (datetime.time)):
                     time_despegue = base_date.replace(hour=atot_val.hour, minute=atot_val.minute, second=atot_val.second)
                else:
                    # String
                    val_str = str(atot_val).strip()
                    if '1900' in val_str: # Excel date
                         pd_ts = pd.to_datetime(val_str)
                         time_despegue = pd_ts.replace(year=2000, month=1, day=1)
                    else:
                        td = pd.to_timedelta(val_str)
                        time_despegue = base_date + td
                
                print(f"  Calculated ATOT: {time_despegue}")
                
                if time_despegue:
                    filtered = group[group['timestamp'] >= time_despegue]
                    print(f"  Points >= ATOT: {len(filtered)}")
                    
                    if not filtered.empty:
                        print(f"  First filtered point time: {filtered['timestamp'].min()}")
                        print(f"  Distance to first point from ATOT: {(filtered['timestamp'].min() - time_despegue).total_seconds()} seconds")
            except Exception as e:
                print(f"  Error parsing ATOT: {e}")
        else:
            print("  No Plan Row found for DICMD")

import datetime
if __name__ == "__main__":
    main()
