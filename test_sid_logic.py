import pandas as pd
from functions.data_loader import _assign_missing_sids

# Create dummy dataframe with missing SIDs
data = {
    'PistaDesp': ['LEBL-24L', 'LEBL-06R', 'LEBL-24L'],
    'RutaSACTA': [
        'DCT OLOXO DCT ...',  # Should find OLOXO -> OLOXO-C
        'DCT NATPI DCT ...',  # Should find NATPI -> NATPI-R (if 06R)
        'DCT UNKNOWN ...'     # Should remain missing
    ],
    'ProcDesp': ['-', None, '-']
}
df = pd.DataFrame(data)

print("Before assignment:")
print(df)

print("\nRunning assignment...")
df_fixed = _assign_missing_sids(df, verbose=True)

print("\nAfter assignment:")
print(df_fixed)

# Verify
assert df_fixed.iloc[0]['ProcDesp'] == 'OLOXO-C'
assert df_fixed.iloc[1]['ProcDesp'] == 'NATPI-R' 
print("\nSUCCESS: Unit test passed.")
