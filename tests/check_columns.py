
import pandas as pd
import os

plan_path = "Inputs/P3_DEP_LEBL.xlsx"
df_plan = pd.read_excel(plan_path)
print(df_plan.columns.tolist())
