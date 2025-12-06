"""
Quick test to verify the optimized geo_utils functions work correctly
"""
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(__file__)))

import numpy as np
from functions.geo_utils import latlon_to_xy, xy_to_latlon
import constants

print("Testing optimized geo_utils functions...")
print("=" * 60)

# Test 1: Single value (should use scalar path)
print("\nTest 1: Single coordinate conversion")
lat1, lon1 = 41.2971, 2.0785  # Barcelona Airport
x1, y1 = latlon_to_xy(lat1, lon1)
print(f"  Input: ({lat1}, {lon1})")
print(f"  Output: ({x1:.6f}, {y1:.6f}) NM")

# Test 2: Array of values (should use vectorized path)
print("\nTest 2: Array of coordinates (vectorized)")
lats = np.array([41.2971, 41.30, 41.31, 41.32])
lons = np.array([2.0785, 2.08, 2.09, 2.10])
xs, ys = latlon_to_xy(lats, lons)
print(f"  Input: {len(lats)} coordinates")
print(f"  First output: ({xs[0]:.6f}, {ys[0]:.6f}) NM")
print(f"  Last output: ({xs[-1]:.6f}, {ys[-1]:.6f}) NM")

# Test 3: Round-trip conversion
print("\nTest 3: Round-trip conversion (lat/lon -> x/y -> lat/lon)")
lat_back, lon_back = xy_to_latlon(xs, ys)
lat_diff = np.abs(lats - lat_back)
lon_diff = np.abs(lons - lon_back)
print(f"  Max latitude error: {np.max(lat_diff):.10f} degrees")
print(f"  Max longitude error: {np.max(lon_diff):.10f} degrees")

if np.max(lat_diff) < 1e-6 and np.max(lon_diff) < 1e-6:
    print("  ✓ Round-trip conversion PASSED (error < 1e-6 degrees)")
else:
    print("  ✗ Round-trip conversion FAILED")

# Test 4: Verify center point
print("\nTest 4: TMA center should map to (0, 0)")
x_center, y_center = latlon_to_xy(constants.TMA_CENTER_LAT, constants.TMA_CENTER_LON)
dist_from_origin = np.sqrt(x_center**2 + y_center**2)
print(f"  TMA Center: ({constants.TMA_CENTER_LAT}, {constants.TMA_CENTER_LON})")
print(f"  Mapped to: ({x_center:.10f}, {y_center:.10f}) NM")
print(f"  Distance from origin: {dist_from_origin:.10f} NM")

if dist_from_origin < 1e-6:
    print("  ✓ Center point test PASSED")
else:
    print("  ✗ Center point test FAILED")

print("\n" + "=" * 60)
print("All tests completed!")
