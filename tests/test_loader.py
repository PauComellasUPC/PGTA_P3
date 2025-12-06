import pytest
import pandas as pd
import numpy as np
import os
import sys
from functions.project_loader import read_radar_csv, read_flights_csv, correct_altitude_for_qnh

# Helper to create temp csv
def create_temp_csv(path, content):
    with open(path, 'w') as f:
        f.write(content)

def test_correct_altitude_for_qnh():
    # Setup data
    df = pd.DataFrame({
        'h': [1000, 5000, 7000, 10000], # ft
        'callsign': ['A', 'B', 'C', 'D']
    })
    
    # QNH = 1023.25 (+10 hPa vs standard)
    # Correction = (1023.25 - 1013.25) * 27 = 10 * 27 = 270 ft
    # Should apply to <= 6000 only (1000, 5000)
    
    df_corr = correct_altitude_for_qnh(df.copy(), qnh=1023.25)
    
    assert df_corr.loc[0, 'h'] == 1270
    assert df_corr.loc[1, 'h'] == 5270
    assert df_corr.loc[2, 'h'] == 7000 # Unchanged
    assert df_corr.loc[3, 'h'] == 10000 # Unchanged

def test_read_radar_csv(tmp_path):
    # Create dummy radar CSV
    # lat, lon, h, ToD, rho, theta, FL, callsign, ...
    # We need lat/lon in range [40.9, 41.7], [1.5, 2.6]
    
    csv_content = """LAT;LON;H(ft);Time;FL;TI;STAT
41.0;2.0;1000;10:00:00;10;TEST01;airborne
41.2;2.1;7000;10:00:01;70;TEST02;airborne
42.0;2.0;1000;10:00:02;10;OUTSIDE;airborne
41.0;3.0;1000;10:00:03;10;OUTSIDE2;airborne
"""
    f = tmp_path / "radar.csv"
    create_temp_csv(f, csv_content)
    
    df = read_radar_csv(f, qnh=1013.25)
    
    # Check rows
    # Should keep TEST01 and TEST02
    # OUTSIDE (lat 42.0 > 41.7) should be removed
    # OUTSIDE2 (lon 3.0 > 2.6) should be removed
    
    assert len(df) == 2
    assert 'TEST01' in df.index.get_level_values('callsign')
    assert 'TEST02' in df.index.get_level_values('callsign')
    assert 'OUTSIDE' not in df.index.get_level_values('callsign')
    
    # Check columns normalized
    assert 'lat' in df.columns
    assert 'lon' in df.columns
    assert 'h' in df.columns
    
    # Check ToD index
    assert isinstance(df.index.get_level_values('ToD'), pd.DatetimeIndex)

def test_read_flights_csv(tmp_path):
    csv_content = """Indicativo;Destino;ATOT;PistaDesp
VLG123;LEMD;10:00:00;24L
RYR456;LEBL;10:05:00;06R
"""
    f = tmp_path / "flights.csv"
    create_temp_csv(f, csv_content)
    
    df = read_flights_csv(f)
    
    assert len(df) == 2
    assert 'callsign' in df.columns
    assert 'destino' in df.columns
    assert 'ATOT' in df.columns
    assert 'PistaDesp' in df.columns
    
    assert df.iloc[0]['callsign'] == 'VLG123'
    assert pd.api.types.is_datetime64_any_dtype(df['ATOT'])
