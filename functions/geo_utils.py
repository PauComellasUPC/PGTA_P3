# geo_utils.py - Funciones de proyección estereográfica y cálculo de distancias
# Proyecto 3 - PGTA

import math
from typing import Tuple
import constants

def geodetic_to_conformal_lat(lat_rad: float) -> float:
    """
    Convierte latitud geodésica (WGS84) a latitud conforme.
    e = 0.0818191908426 (Excentricidad WGS84)
    """
    e = 0.0818191908426
    
    # Fórmula de latitud conforme
    # chi = 2 * atan( ((1 - e*sin(lat)) / (1 + e*sin(lat)))^(e/2) * tan(pi/4 + lat/2) ) - pi/2
    
    sin_lat = math.sin(lat_rad)
    term1 = ((1 - e * sin_lat) / (1 + e * sin_lat)) ** (e / 2)
    term2 = math.tan(math.pi / 4 + lat_rad / 2)
    
    chi = 2 * math.atan(term1 * term2) - math.pi / 2
    return chi

def geodetic_to_stereographic(lat: float, lon: float,
                              lat0: float = constants.TMA_CENTER_LAT,
                              lon0: float = constants.TMA_CENTER_LON,
                              R: float = constants.RADIO_ESFERA_CONFORME_NM) -> Tuple[float, float]:
    # Validación de rangos
    if not (-90 <= lat <= 90):
        raise ValueError(f"Latitud fuera de rango: {lat}. Debe estar entre -90 y 90")
    if not (-180 <= lon <= 180):
        raise ValueError(f"Longitud fuera de rango: {lon}. Debe estar entre -180 y 180")

    # A radianes
    lat_rad = math.radians(lat)
    lon_rad = math.radians(lon)
    lat0_rad = math.radians(lat0)
    lon0_rad = math.radians(lon0)
    
    # Convertir a latitud conforme
    chi = geodetic_to_conformal_lat(lat_rad)
    chi0 = geodetic_to_conformal_lat(lat0_rad)

    # Estereográfica Esférica usando Latitud Conforme
    dlon = lon_rad - lon0_rad
    
    # Usamos chi en lugar de lat_rad para la proyección esférica
    denominator = 1 + math.sin(chi0) * math.sin(chi) + \
                  math.cos(chi0) * math.cos(chi) * math.cos(dlon)
                  
    if abs(denominator) < 1e-10:
        raise ValueError(f"Denominador muy pequeño en proyección: {denominator}")

    k = (2 * R) / denominator
    x = k * math.cos(chi) * math.sin(dlon)
    y = k * (math.cos(chi0) * math.sin(chi) -
             math.sin(chi0) * math.cos(chi) * math.cos(dlon))
    return x, y

def calculate_distance_2d(x1: float, y1: float, x2: float, y2: float) -> float:
    return math.sqrt((x2 - x1)**2 + (y2 - y1)**2)

def calculate_distance_to_threshold(lat: float, lon: float,
                                    thr_lat: float, thr_lon: float) -> float:
    x1, y1 = geodetic_to_stereographic(lat, lon)
    x2, y2 = geodetic_to_stereographic(thr_lat, thr_lon)
    return calculate_distance_2d(x1, y1, x2, y2)

def calculate_bearing(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    lat1_rad = math.radians(lat1)
    lat2_rad = math.radians(lat2)
    dlon = math.radians(lon2 - lon1)
    y = math.sin(dlon) * math.cos(lat2_rad)
    x = (math.cos(lat1_rad) * math.sin(lat2_rad) -
         math.sin(lat1_rad) * math.cos(lat2_rad) * math.cos(dlon))
    bearing = math.degrees(math.atan2(y, x))
    return (bearing + 360) % 360

def conformal_to_geodetic_lat(chi_rad: float, max_iter: int = 20, tol: float = 1e-12) -> float:
    """
    Inverse of geodetic_to_conformal_lat using iterative method.
    Converts conformal latitude back to geodetic latitude.
    """
    e = 0.0818191908426
    # Series expansion for inverse conformal latitude (Snyder, eq 3-5)
    # Much more stable and accurate than Newton-Raphson for this purpose
    
    e2 = e * e
    e4 = e2 * e2
    e6 = e4 * e2
    e8 = e4 * e4
    
    c1 = e2/2 + 5*e4/24 + e6/12 + 13*e8/360
    c2 = 7*e4/48 + 29*e6/240 + 811*e8/11520
    c3 = 7*e6/120 + 81*e8/1120
    c4 = 4279*e8/161280
    
    chi = chi_rad
    sin_2chi = math.sin(2 * chi)
    sin_4chi = math.sin(4 * chi)
    sin_6chi = math.sin(6 * chi)
    sin_8chi = math.sin(8 * chi)
    
    lat_rad = chi + c1*sin_2chi + c2*sin_4chi + c3*sin_6chi + c4*sin_8chi
    
    return lat_rad


def stereographic_to_geodetic(x: float, y: float,
                              lat0: float = constants.TMA_CENTER_LAT,
                              lon0: float = constants.TMA_CENTER_LON,
                              R: float = constants.RADIO_ESFERA_CONFORME_NM) -> Tuple[float, float]:
    """
    Inverse stereographic projection: converts (x, y) in NM back to (lat, lon) in degrees.
    """
    # Convert to radians
    lat0_rad = math.radians(lat0)
    lon0_rad = math.radians(lon0)
    
    # Get conformal latitude of center
    chi0 = geodetic_to_conformal_lat(lat0_rad)
    
    # Calculate rho (distance from origin)
    rho = math.sqrt(x**2 + y**2)
    
    # Handle special case: origin
    if rho < 1e-10:
        return lat0, lon0
    
    # Calculate c (angular distance)
    c = 2 * math.atan(rho / (2 * R))
    
    # Calculate conformal latitude
    chi = math.asin(math.cos(c) * math.sin(chi0) + (y * math.sin(c) * math.cos(chi0)) / rho)
    
    # Calculate longitude
    lon_rad = lon0_rad + math.atan2(x * math.sin(c), 
                                     rho * math.cos(chi0) * math.cos(c) - y * math.sin(chi0) * math.sin(c))
    
    # Convert conformal latitude back to geodetic
    lat_rad = conformal_to_geodetic_lat(chi)
    
    # Convert to degrees
    lat = math.degrees(lat_rad)
    lon = math.degrees(lon_rad)
    
    return lat, lon

# Alias functions for clearer naming
import numpy as np
import pandas as pd
from typing import Union

def latlon_to_xy(lat: Union[float, np.ndarray], lon: Union[float, np.ndarray]) -> Tuple[Union[float, np.ndarray], Union[float, np.ndarray]]:
    """
    Convert latitude/longitude to stereographic x/y coordinates.
    Supports both scalar and array inputs with full vectorization.
    """
    if isinstance(lat, (list, np.ndarray)) or isinstance(lon, (list, np.ndarray)):
        # Fully vectorized version using numpy
        lat_arr = np.asarray(lat, dtype=float)
        lon_arr = np.asarray(lon, dtype=float)
        
        # Constants
        lat0_rad = np.radians(constants.TMA_CENTER_LAT)
        lon0_rad = np.radians(constants.TMA_CENTER_LON)
        R = constants.RADIO_ESFERA_CONFORME_NM
        e = 0.0818191908426
        
        # Convert to radians
        lat_rad = np.radians(lat_arr)
        lon_rad = np.radians(lon_arr)
        
        # Vectorized conformal latitude conversion
        sin_lat = np.sin(lat_rad)
        term1 = ((1 - e * sin_lat) / (1 + e * sin_lat)) ** (e / 2)
        term2 = np.tan(np.pi / 4 + lat_rad / 2)
        chi = 2 * np.arctan(term1 * term2) - np.pi / 2
        
        # Conformal latitude of center
        sin_lat0 = np.sin(lat0_rad)
        term1_0 = ((1 - e * sin_lat0) / (1 + e * sin_lat0)) ** (e / 2)
        term2_0 = np.tan(np.pi / 4 + lat0_rad / 2)
        chi0 = 2 * np.arctan(term1_0 * term2_0) - np.pi / 2
        
        # Stereographic projection
        dlon = lon_rad - lon0_rad
        denominator = 1 + np.sin(chi0) * np.sin(chi) + np.cos(chi0) * np.cos(chi) * np.cos(dlon)
        
        k = (2 * R) / denominator
        x_arr = k * np.cos(chi) * np.sin(dlon)
        y_arr = k * (np.cos(chi0) * np.sin(chi) - np.sin(chi0) * np.cos(chi) * np.cos(dlon))
        
        return x_arr, y_arr
    else:
        return geodetic_to_stereographic(lat, lon)

def xy_to_latlon(x: Union[float, np.ndarray], y: Union[float, np.ndarray]) -> Tuple[Union[float, np.ndarray], Union[float, np.ndarray]]:
    """
    Convert stereographic x/y coordinates to latitude/longitude.
    Supports both scalar and array inputs with full vectorization.
    """
    if isinstance(x, (list, np.ndarray)) or isinstance(y, (list, np.ndarray)):
        # Fully vectorized version using numpy
        x_arr = np.asarray(x, dtype=float)
        y_arr = np.asarray(y, dtype=float)
        
        # Constants
        lat0_rad = np.radians(constants.TMA_CENTER_LAT)
        lon0_rad = np.radians(constants.TMA_CENTER_LON)
        R = constants.RADIO_ESFERA_CONFORME_NM
        e = 0.0818191908426
        
        # Get conformal latitude of center
        sin_lat0 = np.sin(lat0_rad)
        term1_0 = ((1 - e * sin_lat0) / (1 + e * sin_lat0)) ** (e / 2)
        term2_0 = np.tan(np.pi / 4 + lat0_rad / 2)
        chi0 = 2 * np.arctan(term1_0 * term2_0) - np.pi / 2
        
        # Calculate rho (distance from origin)
        rho = np.sqrt(x_arr**2 + y_arr**2)
        
        # Calculate c (angular distance)
        c = 2 * np.arctan(rho / (2 * R))
        
        # Calculate conformal latitude (handle rho=0 case)
        chi = np.where(rho < 1e-10,
                       chi0,
                       np.arcsin(np.cos(c) * np.sin(chi0) + (y_arr * np.sin(c) * np.cos(chi0)) / rho))
        
        # Calculate longitude
        lon_rad = np.where(rho < 1e-10,
                           lon0_rad,
                           lon0_rad + np.arctan2(x_arr * np.sin(c),
                                                  rho * np.cos(chi0) * np.cos(c) - y_arr * np.sin(chi0) * np.sin(c)))
        
        # Convert conformal latitude back to geodetic (vectorized)
        e2 = e * e
        e4 = e2 * e2
        e6 = e4 * e2
        e8 = e4 * e4
        
        c1 = e2/2 + 5*e4/24 + e6/12 + 13*e8/360
        c2 = 7*e4/48 + 29*e6/240 + 811*e8/11520
        c3 = 7*e6/120 + 81*e8/1120
        c4 = 4279*e8/161280
        
        lat_rad = chi + c1*np.sin(2*chi) + c2*np.sin(4*chi) + c3*np.sin(6*chi) + c4*np.sin(8*chi)
        
        # Convert to degrees
        lat_arr = np.degrees(lat_rad)
        lon_arr = np.degrees(lon_rad)
        
        return lat_arr, lon_arr
    else:
        return stereographic_to_geodetic(x, y)

def add_xy_to_dataframe(df: pd.DataFrame, lat_col: str = 'lat', lon_col: str = 'lon',
                        x_col: str = 'x', y_col: str = 'y') -> pd.DataFrame:
    """
    Vectorized transformation: adds x, y columns to a DataFrame based on lat, lon columns.
    
    Args:
        df: DataFrame with latitude and longitude columns
        lat_col: Name of latitude column
        lon_col: Name of longitude column
        x_col: Name for output x column
        y_col: Name for output y column
        
    Returns:
        DataFrame with added x, y columns
    """
    df = df.copy()
    x_vals, y_vals = latlon_to_xy(df[lat_col].values, df[lon_col].values)
    df[x_col] = x_vals
    df[y_col] = y_vals
    return df

def meters_to_nm(meters: Union[float, np.ndarray]) -> Union[float, np.ndarray]:
    """
    Convert meters to nautical miles.
    1 NM = 1852 meters
    """
    return meters / 1852.0

def nm_to_meters(nm: Union[float, np.ndarray]) -> Union[float, np.ndarray]:
    """
    Convert nautical miles to meters.
    1 NM = 1852 meters
    """
    return nm * 1852.0

def test_projection():
    print("\n" + "="*80)
    print("TEST DE PROYECCIÓN ESTEREOGRÁFICA")
    print("="*80)

    lat_tma = constants.TMA_CENTER_LAT
    lon_tma = constants.TMA_CENTER_LON
    x_tma, y_tma = geodetic_to_stereographic(lat_tma, lon_tma)
    print(f"\nCentro TMA ({lat_tma:.6f}°N, {lon_tma:.6f}°E):")
    print(f"  → x={x_tma:.3f} NM, y={y_tma:.3f} NM")
    print(f"  → Distancia al origen: {math.sqrt(x_tma**2 + y_tma**2):.3f} NM (debe ser ~0)")

    lat_24l = constants.THR_24L_LAT
    lon_24l = constants.THR_24L_LON
    x_24l, y_24l = geodetic_to_stereographic(lat_24l, lon_24l)
    print(f"\nUmbral 24L ({lat_24l:.6f}°N, {lon_24l:.6f}°E):")
    print(f"  → x={x_24l:.3f} NM, y={y_24l:.3f} NM")

    lat_06r = constants.THR_06R_LAT
    lon_06r = constants.THR_06R_LON
    x_06r, y_06r = geodetic_to_stereographic(lat_06r, lon_06r)
    print(f"\nUmbral 06R ({lat_06r:.6f}°N, {lon_06r:.6f}°E):")
    print(f"  → x={x_06r:.3f} NM, y={y_06r:.3f} NM")

    dist_umbr = calculate_distance_2d(x_24l, y_24l, x_06r, y_06r)
    print(f"\nDistancia entre umbrales 24L y 06R: {dist_umbr:.3f} NM")
    print(f"  (debe ser aprox. 1.6-2.0 NM para pistas paralelas de LEBL)")

if __name__ == "__main__":
    test_projection()

def point_in_quadrilateral(lat: float, lon: float, corners: dict) -> bool:
    """
    Check if a point (lat, lon) is inside a quadrilateral defined by four corners.
    Uses cross product method to determine if point is on same side of all edges.
    """
    def sign(p1, p2, p3):
        return (p1[0] - p3[0]) * (p2[1] - p3[1]) - (p2[0] - p3[0]) * (p1[1] - p3[1])
    
    point = (lat, lon)
    edges = [
        (corners['top_left'], corners['top_right']),
        (corners['top_right'], corners['bottom_right']),
        (corners['bottom_right'], corners['bottom_left']),
        (corners['bottom_left'], corners['top_left'])
    ]
    signs = [sign(point, edge_start, edge_end) for edge_start, edge_end in edges]
    return all(s >= 0 for s in signs) or all(s <= 0 for s in signs)

