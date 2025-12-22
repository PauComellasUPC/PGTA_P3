import pandas as pd
import sys
import os

fpath = "Inputs/P3_00h_04h.csv"
print(f"Testing load of {fpath}...")

try:
    df = pd.read_csv(fpath, low_memory=False, sep=';', decimal=',')
    print(f"Success! Shape: {df.shape}")
    print("Columns:", df.columns.tolist())
    if 'Time' in df.columns:
        print("Time sample:", df['Time'].iloc[0])
except Exception as e:
    print(f"CRASHED: {e}")
    import traceback
    traceback.print_exc()
