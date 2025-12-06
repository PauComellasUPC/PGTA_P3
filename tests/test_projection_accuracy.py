
import sys
import os
import numpy as np
import pandas as pd

# Add project root to sys.path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from functions.geo_utils import latlon_to_xy, xy_to_latlon
import constants

def main():
    print("Testing Projection Round-Trip Accuracy")
    print("="*40)
    
    # Test points around LEBL
    lats = np.array([41.2971, 41.28, 41.3, 41.25])
    lons = np.array([2.0785, 2.08, 2.1, 2.05])
    
    print(f"Original Lats: {lats}")
    print(f"Original Lons: {lons}")
    
    # Forward transform
    xs, ys = latlon_to_xy(lats, lons)
    print(f"\nStereographic X: {xs}")
    print(f"Stereographic Y: {ys}")
    
    # Inverse transform
    lats_new, lons_new = xy_to_latlon(xs, ys)
    print(f"\nRecovered Lats: {lats_new}")
    print(f"Recovered Lons: {lons_new}")
    
    # Error
    lat_err = np.abs(lats - lats_new)
    lon_err = np.abs(lons - lons_new)
    
    print(f"\nMax Lat Error: {np.max(lat_err):.10f} degrees")
    print(f"Max Lon Error: {np.max(lon_err):.10f} degrees")
    
    # Distance error in meters (approx)
    # 1 deg lat ~ 111 km = 111,000 m
    lat_err_m = np.max(lat_err) * 111000
    lon_err_m = np.max(lon_err) * 111000 * np.cos(np.radians(41.3))
    
    print(f"\nMax Lat Error (m): {lat_err_m:.6f} m")
    print(f"Max Lon Error (m): {lon_err_m:.6f} m")
    
    if np.max(lat_err_m) > 1.0 or np.max(lon_err_m) > 1.0:
        print("\nFAIL: Error is too large (> 1 meter)")
    else:
        print("\nPASS: Error is acceptable (< 1 meter)")

    print("\n" + "="*40)
    print("Testing Conformal Latitude Conversion Only")
    from functions.geo_utils import geodetic_to_conformal_lat, conformal_to_geodetic_lat
    import math
    
    lat_rad = math.radians(41.3)
    chi = geodetic_to_conformal_lat(lat_rad)
    lat_rec_rad = conformal_to_geodetic_lat(chi)
    lat_rec = math.degrees(lat_rec_rad)
    
    print(f"Original Lat: 41.3")
    print(f"Recovered Lat: {lat_rec}")
    print(f"Error (deg): {abs(41.3 - lat_rec)}")
    print(f"Error (m): {abs(41.3 - lat_rec) * 111000}")

if __name__ == "__main__":
    main()
