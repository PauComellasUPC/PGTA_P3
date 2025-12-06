"""
kml_generator.py - Generate KML/KMZ files for Google Earth
Proyecto 3 - PGTA
"""

import os
import pandas as pd

def generate_turn_starts_kml(df_turns: pd.DataFrame, output_path: str):
    """
    Generate a KML file with placemarks for turn start points.
    
    Args:
        df_turns: DataFrame with turn start data (lat_turn, lon_turn, callsign, etc.)
        output_path: Path to save the .kml file
    """
    
    kml_header = """<?xml version="1.0" encoding="UTF-8"?>
<kml xmlns="http://www.opengis.net/kml/2.2">
  <Document>
    <name>Turn Start Points</name>
    <Style id="turnPoint">
      <IconStyle>
        <scale>0.8</scale>
        <Icon>
          <href>http://maps.google.com/mapfiles/kml/shapes/placemark_circle.png</href>
        </Icon>
        <color>ff0000ff</color> <!-- Red -->
      </IconStyle>
      <LabelStyle>
        <scale>0.7</scale>
      </LabelStyle>
    </Style>
"""
    
    kml_footer = """  </Document>
</kml>
"""
    
    body = ""
    
    for idx, row in df_turns.iterrows():
        lat = row.get('lat_turn')
        lon = row.get('lon_turn')
        alt = row.get('alt_turn', 0)
        callsign = row.get('callsign', 'UNKNOWN')
        method = row.get('detection_method', 'Unknown')
        
        if pd.isna(lat) or pd.isna(lon):
            continue
            
        description = (
            f"Callsign: {callsign}<br/>"
            f"Method: {method}<br/>"
            f"Alt: {alt:.1f} ft<br/>"
            f"Time: {row.get('time_turn', '')}"
        )
        
        placemark = f"""    <Placemark>
      <name>{callsign}</name>
      <description><![CDATA[{description}]]></description>
      <styleUrl>#turnPoint</styleUrl>
      <Point>
        <coordinates>{lon},{lat},{alt}</coordinates>
        <altitudeMode>absolute</altitudeMode>
      </Point>
    </Placemark>
"""
        body += placemark
        
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(kml_header + body + kml_footer)
        
    print(f"Generated KML file: {output_path}")
