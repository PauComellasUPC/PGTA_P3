
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import os
import sys

def main():
    print("="*80)
    print("GENERANT GRÀFIC D'EVOLUCIÓ DE SEPARACIÓ")
    print("="*80)

    input_csv = "Outputs/violations_analysis.csv"
    output_plot = "Outputs/plots/separation_evolution.png"
    
    if not os.path.exists(input_csv):
        print(f"  AVÍS: No s'ha trobat {input_csv}. Saltant gràfic.")
        return

    try:
        df = pd.read_csv(input_csv)
        if df.empty:
            print("  AVÍS: L'arxiu d'anàlisi està buit.")
            return
            
        print(f"  Carregats {len(df)} registres per al gràfic.")
        
        # Prepare plot
        plt.figure(figsize=(14, 8))
        
        # --- TMA Data ---
        # Parse time TMA
        # Format in CSV like HH:MM:SS:mmm. Replace last : with . for parsing.
        # Check if time_tma is present and not null
        if 'time_tma' in df.columns:
            # Drop rows where time_tma is missing
            df_tma = df.dropna(subset=['time_tma', 'distance_tma_nm']).copy()
            
            if not df_tma.empty:
                # Fix timestamp format: HH:MM:SS:mmm -> HH:MM:SS.mmm
                df_tma['time_tma_dt'] = pd.to_datetime(
                    '2000-01-01 ' + df_tma['time_tma'].astype(str).str.replace(r':(\d{3})$', r'.\1', regex=True),
                    format='%Y-%m-%d %H:%M:%S.%f', errors='coerce'
                )
                
                plt.scatter(
                    df_tma['time_tma_dt'], 
                    df_tma['distance_tma_nm'], 
                    alpha=0.6, 
                    s=20, 
                    color='orange', 
                    label='Distància TMA'
                )
        
        # --- TWR Data ---
        if 'time_twr' in df.columns:
            df_twr = df.dropna(subset=['time_twr', 'distance_twr_nm']).copy()
            
            if not df_twr.empty:
                df_twr['time_twr_dt'] = pd.to_datetime(
                    '2000-01-01 ' + df_twr['time_twr'].astype(str).str.replace(r':(\d{3})$', r'.\1', regex=True),
                    format='%Y-%m-%d %H:%M:%S.%f', errors='coerce'
                )
                
                plt.scatter(
                    df_twr['time_twr_dt'], 
                    df_twr['distance_twr_nm'], 
                    alpha=0.6, 
                    s=20, 
                    color='blue', 
                    label='Distància TWR'
                )

        # --- Formatting ---
        plt.axhline(y=3.0, color='red', linestyle='--', linewidth=2, label='Mínim 3 NM')
        
        plt.title('Evolució Temporal de la Separació entre Aeronaus', fontsize=16)
        plt.xlabel('Hora del Dia (UTC)', fontsize=12)
        plt.ylabel('Distància (NM)', fontsize=12)
        plt.legend()
        plt.grid(True, alpha=0.3)
        
        # Format X-axis to show HH:MM
        plt.gca().xaxis.set_major_formatter(mdates.DateFormatter('%H:%M'))
        
        os.makedirs(os.path.dirname(output_plot), exist_ok=True)
        plt.savefig(output_plot, dpi=300, bbox_inches='tight')
        plt.close()
        
        print(f"  Gràfic guardat a: {output_plot}")

    except Exception as e:
        print(f"  ERROR generant gràfic: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()
