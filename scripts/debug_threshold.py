
import sys
import os
import pandas as pd
import numpy as np

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import constants
from functions.geo_utils import point_in_quadrilateral, latlon_to_xy

def main():
    print("DEBUGGING THRESHOLD LOGIC")
    
    # 1. Test Point in Polygon
    corners = constants.THR_06R_SQUARE_CORNERS
    print(f"Corners: {corners}")
    
    # Calculate Centroid
    lats = [c[0] for c in corners.values()]
    lons = [c[1] for c in corners.values()]
    center_lat = sum(lats)/4
    center_lon = sum(lons)/4
    print(f"Center: {center_lat}, {center_lon}")
    
    in_center = point_in_quadrilateral(center_lat, center_lon, corners)
    print(f"Is Center Inside? {in_center} (Expect True)")
    
    out_point_lat = center_lat + 0.01
    in_out = point_in_quadrilateral(out_point_lat, center_lon, corners)
    print(f"Is Outside Point Inside? {in_out} (Expect False)")
    
    # 2. Check Flights
    print("\nChecking Flights against 06R Threshold...")
    radar_path = "Inputs/P3_04h_08h_with_xy.csv"
    plan_path = "Inputs/P3_DEP_LEBL.xlsx"
    
    from functions.data_loader import load_and_filter_data
    df, df_plan = load_and_filter_data(radar_path, plan_path)
    
    # Filter for 24L departures
    df_plan_24l = df_plan[df_plan['PistaDesp'].astype(str).str.contains('24L')]
    callsigns_24l = df_plan_24l['callsign_norm'].unique()
    
    print(f"Found {len(callsigns_24l)} 24L departures in plan")
    
    missed_count = 0
    passed_count = 0
    
    for callsign in callsigns_24l:
        flight_data = df[df['callsign'] == callsign]
        if len(flight_data) == 0:
            continue
            
        # Check if ANY point is in square
        if 'lat' in flight_data.columns:
            lats = flight_data['lat'].values
            lons = flight_data['lon'].values
        elif 'LAT' in flight_data.columns:
            lats = flight_data['LAT'].values
            lons = flight_data['LON'].values
        else:
            print("No lat columns")
            continue
            
        # Manual check
        any_in = False
        for i in range(len(lats)):
            if point_in_quadrilateral(lats[i], lons[i], corners):
                any_in = True
                break
        
        if any_in:
            passed_count += 1
        else:
            missed_count += 1
            print(f"Flight {callsign} MISSED the square (Strict Check)")
            
    print(f"\nSummary (Strict Python Check):")
    print(f"Passed: {passed_count}")
    print(f"Missed: {missed_count}")

if __name__ == "__main__":
    main()
