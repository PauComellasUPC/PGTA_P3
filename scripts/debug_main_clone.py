import sys
import os
import time
import shutil
import warnings
warnings.simplefilter(action='ignore', category=FutureWarning)

# Add project root to path
sys.path.append(os.getcwd())

import pandas as pd
# Import geo_utils exactly as main.py does
from functions.geo_utils import add_xy_to_dataframe

# Mimic other imports just in case they trigger something
from scripts import generate_starts
from scripts import analyze_violations
from scripts import analyze_turns
from scripts import analyze_ias
from scripts import analyze_noise_monitor
from scripts import create_advanced_interactive_map
from scripts import generate_reports
from scripts import create_separation_plot
from scripts import create_turn_altitude_histogram
from scripts import create_ias_histograms

print("Debug Main Clone: Starting...")
sys.stdout.flush()

def main():
    print("Debug Main Clone: Inside main")
    sys.stdout.flush()
    
    selected_files = ["P3_00h_04h.csv", "P3_04h_08h.csv"]
    dfs = []
    
    print("Carregant i fusionant dades...")
    sys.stdout.flush()
    
    for fname in selected_files:
        fpath = os.path.join("Inputs", fname)
        if os.path.exists(fpath):
            print(f"  - Llegint {fname}...")
            sys.stdout.flush()
            
            try:
                # EXACT copy of main.py line
                df = pd.read_csv(fpath, low_memory=False, sep=';', decimal=',', dtype={'Time': str})
                print(f"    Success reading {fname}. Shape: {df.shape}")
                print(f"    Columns: {df.columns.tolist()[:5]}...")
                sys.stdout.flush()
            except Exception as e:
                print(f"    Error llegint {fname}: {e}")
                sys.stdout.flush()
                continue
                
            dfs.append(df)
        else:
            print(f"  Avís: Fitxer {fname} no trobat a la carpeta Inputs/.")
            sys.stdout.flush()
            
    if not dfs:
        print("Error: No data loaded.")
        return

    print("Concatenating...")
    sys.stdout.flush()
    df_combined = pd.concat(dfs, ignore_index=True)
    print(f"Total rows: {len(df_combined)}")
    sys.stdout.flush()
    
    print("Calculant projecció estereogràfica (X/Y)...")
    sys.stdout.flush()
    if 'LAT' in df_combined.columns and 'LON' in df_combined.columns:
        try:
            df_combined = add_xy_to_dataframe(df_combined, lat_col='LAT', lon_col='LON', x_col='X', y_col='Y')
            print("XY Done.")
        except Exception as e:
             print(f"ERROR CRITIC en add_xy_to_dataframe: {e}")
             sys.stdout.flush()
    else:
        print("Avís: No s'han trobat columnes LAT/LON. No es poden calcular X/Y.")

    print("Debug Main Clone: Finished Loading.")

if __name__ == "__main__":
    main()
