
import pandas as pd
import matplotlib.pyplot as plt
import os
import sys

def main():
    print("="*80)
    print("GENERANT HISTOGRAMA D'ALÇADA DE VIRATGE")
    print("="*80)

    input_csv = "Outputs/turns_analysis.csv"
    output_plot = "Outputs/plots/turn_altitude_histogram.png"
    
    if not os.path.exists(input_csv):
        print(f"  AVÍS: No s'ha trobat {input_csv}. Saltant gràfic.")
        return

    try:
        df = pd.read_csv(input_csv)
        if df.empty:
            print("  AVÍS: L'arxiu d'anàlisi de viratges està buit.")
            return
            
        if 'alt_turn' not in df.columns:
            print("  ERROR: No s'ha trobat la columna 'alt_turn' a l'arxiu.")
            return
            
        # Filter out NaNs and apply 0-1500ft range
        altitudes = df['alt_turn'].dropna()
        altitudes = altitudes[(altitudes >= 0) & (altitudes <= 1500)]
        
        print(f"  Carregats {len(altitudes)} registres d'alçada per a l'histograma (filtre 0-1500ft).")
        
        # Prepare plot
        plt.figure(figsize=(10, 6))
        
        # Plot Histogram with fixed range
        plt.hist(altitudes, bins=30, range=(0, 1500), color='skyblue', edgecolor='black', alpha=0.7)
        
        # Labels (Catalan)
        plt.title("Distribució d'Alçada a l'Inici del Viratge", fontsize=16)
        plt.xlabel("Alçada (peus)", fontsize=12)
        plt.ylabel("Nombre de vols", fontsize=12)
        plt.grid(axis='y', alpha=0.3)
        
        os.makedirs(os.path.dirname(output_plot), exist_ok=True)
        plt.savefig(output_plot, dpi=300, bbox_inches='tight')
        plt.close()
        
        print(f"  Gràfic guardat a: {output_plot}")

    except Exception as e:
        print(f"  ERROR generant histograma: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()
