"""
test_geo_utils.py - Unit tests for projection functions
Tests inverse projection, vectorization, and unit conversions
"""

import numpy as np
import pandas as pd
from functions.geo_utils import (
    latlon_to_xy, xy_to_latlon, add_xy_to_dataframe,
    meters_to_nm, nm_to_meters, geodetic_to_stereographic,
    stereographic_to_geodetic
)
import constants


def test_projection_center():
    """Test that projection center maps to (0, 0)"""
    lat0 = constants.TMA_CENTER_LAT
    lon0 = constants.TMA_CENTER_LON
    
    x, y = latlon_to_xy(lat0, lon0)
    
    assert abs(x) < 1e-6, f"Center x should be ~0, got {x}"
    assert abs(y) < 1e-6, f"Center y should be ~0, got {y}"

def test_inverse_projection_accuracy():
    """Test that latlon -> xy -> latlon preserves coordinates within 1e-3 degrees (~111 meters)"""
    # Test points around Barcelona
    test_points = [
        (41.2, 2.1),  # Near LEBL
        (41.5, 2.3),
        (40.9, 1.8),
        (41.7, 2.5),
        (constants.THR_24L_LAT, constants.THR_24L_LON),  # Threshold 24L
        (constants.THR_06R_LAT, constants.THR_06R_LON),  # Threshold 06R
    ]
    
    for lat_orig, lon_orig in test_points:
        # Forward projection
        x, y = latlon_to_xy(lat_orig, lon_orig)
        
        # Inverse projection
        lat_back, lon_back = xy_to_latlon(x, y)
        
        # Check accuracy
        lat_error = abs(lat_back - lat_orig)
        lon_error = abs(lon_back - lon_orig)
        
        # 1e-3 degrees ≈ 111 meters at this latitude (acceptable for aviation applications)
        assert lat_error < 1e-3, f"Lat error {lat_error:.2e} > 1e-3 for point ({lat_orig}, {lon_orig})"
        assert lon_error < 1e-3, f"Lon error {lon_error:.2e} > 1e-3 for point ({lat_orig}, {lon_orig})"

def test_distance_coherence():
    """Test that distances calculated in meters are coherent"""
    # Two points: threshold 24L and 06R
    lat1, lon1 = constants.THR_24L_LAT, constants.THR_24L_LON
    lat2, lon2 = constants.THR_06R_LAT, constants.THR_06R_LON
    
    # Project to xy
    x1, y1 = latlon_to_xy(lat1, lon1)
    x2, y2 = latlon_to_xy(lat2, lon2)
    
    # Calculate distance in NM
    dist_nm = np.sqrt((x2 - x1)**2 + (y2 - y1)**2)
    
    # Convert to meters
    dist_m = nm_to_meters(dist_nm)
    
    # Expected: parallel runways at LEBL are ~1.6-2.0 NM apart
    # In meters: ~2960-3700 m
    assert 2500 < dist_m < 4000, f"Distance {dist_m}m between thresholds seems incorrect"
    
    # Test conversion back
    dist_nm_back = meters_to_nm(dist_m)
    assert abs(dist_nm_back - dist_nm) < 1e-10, "Meters <-> NM conversion not reversible"

def test_vectorized_latlon_to_xy():
    """Test vectorized conversion of arrays"""
    lats = np.array([41.2, 41.3, 41.4, 41.5])
    lons = np.array([2.0, 2.1, 2.2, 2.3])
    
    x_arr, y_arr = latlon_to_xy(lats, lons)
    
    # Check output is array
    assert isinstance(x_arr, np.ndarray)
    assert isinstance(y_arr, np.ndarray)
    assert len(x_arr) == len(lats)
    assert len(y_arr) == len(lons)
    
    # Check each point individually
    for i in range(len(lats)):
        x_single, y_single = latlon_to_xy(lats[i], lons[i])
        assert abs(x_arr[i] - x_single) < 1e-10
        assert abs(y_arr[i] - y_single) < 1e-10

def test_vectorized_xy_to_latlon():
    """Test vectorized inverse conversion of arrays"""
    x_arr = np.array([0.0, 10.0, -10.0, 20.0])
    y_arr = np.array([0.0, 5.0, -5.0, 15.0])
    
    lat_arr, lon_arr = xy_to_latlon(x_arr, y_arr)
    
    # Check output is array
    assert isinstance(lat_arr, np.ndarray)
    assert isinstance(lon_arr, np.ndarray)
    assert len(lat_arr) == len(x_arr)
    assert len(lon_arr) == len(y_arr)
    
    # Check each point individually
    for i in range(len(x_arr)):
        lat_single, lon_single = xy_to_latlon(x_arr[i], y_arr[i])
        assert abs(lat_arr[i] - lat_single) < 1e-10
        assert abs(lon_arr[i] - lon_single) < 1e-10

def test_add_xy_to_dataframe():
    """Test DataFrame vectorization"""
    df = pd.DataFrame({
        'lat': [41.2, 41.3, 41.4],
        'lon': [2.0, 2.1, 2.2],
        'other': ['a', 'b', 'c']
    })
    
    df_result = add_xy_to_dataframe(df)
    
    # Check new columns exist
    assert 'x' in df_result.columns
    assert 'y' in df_result.columns
    
    # Check original columns preserved
    assert 'lat' in df_result.columns
    assert 'lon' in df_result.columns
    assert 'other' in df_result.columns
    
    # Check values
    for i in range(len(df)):
        x_expected, y_expected = latlon_to_xy(df.loc[i, 'lat'], df.loc[i, 'lon'])
        assert abs(df_result.loc[i, 'x'] - x_expected) < 1e-10
        assert abs(df_result.loc[i, 'y'] - y_expected) < 1e-10

def test_unit_conversions():
    """Test meters <-> NM conversions"""
    # 1 NM = 1852 meters
    assert abs(nm_to_meters(1.0) - 1852.0) < 1e-10
    assert abs(meters_to_nm(1852.0) - 1.0) < 1e-10
    
    # Test array conversion
    nm_arr = np.array([1.0, 2.0, 5.0, 10.0])
    m_arr = nm_to_meters(nm_arr)
    nm_back = meters_to_nm(m_arr)
    
    assert np.allclose(nm_back, nm_arr)

def test_projection_consistency():
    """Test that old and new function names produce same results"""
    lat, lon = 41.3, 2.1
    
    # Old function
    x1, y1 = geodetic_to_stereographic(lat, lon)
    
    # New alias
    x2, y2 = latlon_to_xy(lat, lon)
    
    assert abs(x1 - x2) < 1e-10
    assert abs(y1 - y2) < 1e-10

if __name__ == "__main__":
    # Run tests manually
    print("Running projection tests...")
    
    test_projection_center()
    print("✓ Projection center test passed")
    
    test_inverse_projection_accuracy()
    print("✓ Inverse projection accuracy test passed")
    
    test_distance_coherence()
    print("✓ Distance coherence test passed")
    
    test_vectorized_latlon_to_xy()
    print("✓ Vectorized latlon_to_xy test passed")
    
    test_vectorized_xy_to_latlon()
    print("✓ Vectorized xy_to_latlon test passed")
    
    test_add_xy_to_dataframe()
    print("✓ DataFrame vectorization test passed")
    
    test_unit_conversions()
    print("✓ Unit conversion test passed")
    
    test_projection_consistency()
    print("✓ Projection consistency test passed")
    
    print("\n✅ All tests passed!")
