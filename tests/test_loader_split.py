
import sys
import os
import pandas as pd

# Add project root to sys.path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from functions.data_loader import load_and_filter_data

def main():
    print("Testing Data Loader Flight Splitting")
    print("="*40)
    
    try:
        df_radar, df_plan = load_and_filter_data(verbose=False)
        
        print("\nChecking for split callsigns:")
        
        target_callsigns = ['UPS242', 'CSDHX', 'ICC02', 'ICC03']
        
        for base_callsign in target_callsigns:
            # Check in plan
            plan_matches = df_plan[df_plan['callsign_original'] == base_callsign] if 'callsign_original' in df_plan.columns else pd.DataFrame()
            
            if not plan_matches.empty:
                # Check in radar
                radar_matches = df_radar[df_radar['callsign'].str.startswith(base_callsign)]
                
                # Verify splitting
                unique_plan = plan_matches['callsign_norm'].unique().tolist()
                unique_radar = radar_matches['callsign'].unique().tolist()
                
                print(f"Base: {base_callsign}")
                print(f"  Plan IDs: {unique_plan}")
                print(f"  Radar IDs: {unique_radar}")
                
                if len(unique_plan) > 1:
                    if len(unique_radar) > 1:
                        print("  RESULT: SPLIT SUCCESS")
                    else:
                        print("  RESULT: SPLIT FAIL (Radar not split)")
                else:
                    print("  RESULT: NO SPLIT NEEDED (Single valid flight)")
            else:
                print(f"\nBase Callsign: {base_callsign} - Not found in filtered plan.")

    except Exception as e:
        print(f"\nERROR: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()
