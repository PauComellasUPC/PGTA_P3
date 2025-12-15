"""
constants.py - Constantes del proyecto
Proyecto 3 - PGTA
"""

# Umbrales de pista
THR_24L_LAT = 41 + 17/60 + 31.99/3600  # 41°17'31.99"N
THR_24L_LON = 2 + 6/60 + 11.81/3600    # 2°06'11.81"E

THR_06R_LAT = 41 + 16/60 + 56.32/3600  # 41°16'56.32"N
THR_06R_LON = 2 + 4/60 + 27.66/3600    # 2°04'27.66"E

# Square area around 24L threshold for threshold crossing detection
# Used for 06R departures to determine when aircraft crosses 24L threshold
# Coordinates from aerial image
THR_24L_SQUARE_CORNERS = {
    'top_left': (41 + 17/60 + 32.10/3600, 2 + 6/60 + 8.20/3600),      # 41°17'32.10"N, 2°6'8.20"E
    'top_right': (41 + 17/60 + 35.03/3600, 2 + 6/60 + 17.14/3600),    # 41°17'35.03"N, 2°6'17.14"E
    'bottom_right': (41 + 17/60 + 32.42/3600, 2 + 6/60 + 19.27/3600), # 41°17'32.42"N, 2°6'19.27"E
    'bottom_left': (41 + 17/60 + 29.89/3600, 2 + 6/60 + 9.97/3600)    # 41°17'29.89"N, 2°6'9.97"E
}

# Bounding box for quick checking (min/max lat/lon)
THR_24L_SQUARE_BOUNDS = {
    'lat_min': 41 + 17/60 + 29.89/3600,  # Bottom-left lat
    'lat_max': 41 + 17/60 + 35.03/3600,  # Top-right lat
    'lon_min': 2 + 6/60 + 8.20/3600,     # Top-left lon
    'lon_max': 2 + 6/60 + 19.27/3600     # Bottom-right lon
}

# Valid start point area - flights must start within this square to be plotted
# Coordinates from user-provided image
VALID_START_SQUARE_CORNERS = {
    'top_left': (41 + 16/60 + 55.73/3600, 2 + 4/60 + 18.92/3600),      # 41°16'55.73"N, 2°4'18.92"E
    'bottom_left': (41 + 16/60 + 52.34/3600, 2 + 4/60 + 20.96/3600),   # 41°16'52.34"N, 2°4'20.96"E
    'top_right': (41 + 17/60 + 35.03/3600, 2 + 6/60 + 17.14/3600),     # 41°17'35.03"N, 2°6'17.14"E (CORRECTED)
    'bottom_right': (41 + 17/60 + 32.42/3600, 2 + 6/60 + 19.27/3600)   # 41°17'32.42"N, 2°6'19.27"E
}

# Bounding box for valid start area (for quick checking)
VALID_START_SQUARE_BOUNDS = {
    'lat_min': 41 + 16/60 + 52.34/3600,  # Bottom-left lat
    'lat_max': 41 + 17/60 + 35.03/3600,  # Top-right lat (CORRECTED)
    'lon_min': 2 + 4/60 + 18.92/3600,    # Top-left lon
    'lon_max': 2 + 6/60 + 19.27/3600     # Bottom-right lon
}


# Square area around 06R threshold for threshold crossing detection
# Used for 24L departures to determine when aircraft crosses 06R threshold
# Coordinates from aerial image
THR_06R_SQUARE_CORNERS = {
    'top_left': (41 + 16/60 + 55.73/3600, 2 + 4/60 + 18.92/3600),      # 41°16'55.73"N, 2°4'18.92"E
    'top_right': (41 + 16/60 + 58.24/3600, 2 + 4/60 + 28.64/3600),     # 41°16'58.24"N, 2°4'28.64"E
    'bottom_right': (41 + 16/60 + 55.44/3600, 2 + 4/60 + 31.16/3600),  # 41°16'55.44"N, 2°4'31.16"E
    'bottom_left': (41 + 16/60 + 52.34/3600, 2 + 4/60 + 20.96/3600)    # 41°16'52.34"N, 2°4'20.96"E
}

# Bounding box for quick checking (min/max lat/lon)
THR_06R_SQUARE_BOUNDS = {
    'lat_min': 41 + 16/60 + 52.34/3600,  # Bottom-left lat
    'lat_max': 41 + 16/60 + 58.24/3600,  # Top-right lat
    'lon_min': 2 + 4/60 + 18.92/3600,    # Top-left lon
    'lon_max': 2 + 4/60 + 31.16/3600     # Bottom-right lon
}


# Centro de proyección estereográfica (TMA)
TMA_CENTER_LAT = 41 + 6/60 + 56.560/3600  # 41°06'56.560"N
TMA_CENTER_LON = 1 + 41/60 + 33.010/3600  # 1°41'33.010"E

# Radio de la esfera conforme
RADIO_ESFERA_CONFORME_NM = 3438.954  # Radio en NM
RADIO_ESFERA_CONFORME_M = 6368942.808  # Radio en metros

RADAR_UPDATE_TIME = 4  # Tiempo de radar en segundos

MINIMA = 3 # Distancia mínima en NM


DVOR_BCN_LAT = 41 + 16/60 + 05.4/3600  # 41°29'33.0"N
DVOR_BCN_LON = 2 + 2/60 + 0.0/3600    # 2°04'59.0"E

# Coordenadas del monitor de ruido
MONITOR_LAT = 41.2719444444
MONITOR_LON = 2.04777777778

# Turn detection settings
TURN_START_BUFFER_SEC = 0  # Buffer time (seconds) after ATOT before checking for turns
