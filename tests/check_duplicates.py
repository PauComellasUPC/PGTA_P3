
import pandas as pd
import os

plan_path = "Inputs/P3_DEP_LEBL.xlsx"
df_plan = pd.read_excel(plan_path)

print(f"Total rows: {len(df_plan)}")
print(f"Unique callsigns: {df_plan['Indicativo'].nunique()}")

duplicates = df_plan[df_plan.duplicated(subset=['Indicativo'], keep=False)]
if not duplicates.empty:
    pd.set_option('display.max_columns', None)
    pd.set_option('display.width', 1000)
    print(f"\nFound {len(duplicates)} rows with duplicate callsigns:")
    print(duplicates[['Indicativo', 'PistaDesp', 'ATOT', 'ProcDesp']].sort_values('Indicativo'))
else:
    print("\nNo duplicate callsigns found.")

print("\nUnique PistaDesp values:")
print(df_plan['PistaDesp'].unique())

print("\nATOT dtype:")
print(df_plan['ATOT'].dtype)
print(df_plan['ATOT'].head())
