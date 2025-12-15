import pandas as pd
import sys

def inspect_excel(path, f):
    f.write(f"\n--- Inspecting {path} ---\n")
    try:
        df = pd.read_excel(path, nrows=5)
        f.write(f"Columns: {list(df.columns)}\n")
        f.write("First 2 rows:\n")
        f.write(df.head(2).to_string() + "\n")
    except Exception as e:
        f.write(f"Error reading {path}: {e}\n")

with open("inspection_result.txt", "w") as f:
    inspect_excel("Inputs/P3_DEP_LEBL.xlsx", f)
    inspect_excel("Inputs/Tabla_misma_SID_06R.xlsx", f)
    inspect_excel("Inputs/Tabla_misma_SID_24L.xlsx", f)
