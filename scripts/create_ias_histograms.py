import pandas as pd
import matplotlib.pyplot as plt
import os
import sys

def create_histogram(df, column, title, output_path, color='skyblue', xlabel="IAS (knots)", min_val=None, max_val=None):
    """
    Creates and saves a histogram for a specific column.
    """
    try:
        if column not in df.columns:
            print(f"  AVÍS: No s'ha trobat la columna '{column}'.")
            return

        data = df[column].dropna()
        
        # Apply filters if specified
        if min_val is not None:
            data = data[data >= min_val]
        if max_val is not None:
            data = data[data <= max_val]

        if data.empty:
            print(f"  AVÍS: Dades buides per a '{column}' (després de filtrar).")
            return
            
        count = len(data)
        
        plt.figure(figsize=(10, 6))
        plt.hist(data, bins=30, color=color, edgecolor='black', alpha=0.7)
        
        plt.title(title, fontsize=16)
        plt.xlabel(xlabel, fontsize=12)
        plt.ylabel("Nombre de vols", fontsize=12)
        plt.grid(axis='y', alpha=0.3)
        
        # Add mean/median stats line
        if not data.empty:
            mean_val = data.mean()
            plt.axvline(mean_val, color='red', linestyle='dashed', linewidth=1, label=f'Mitjana: {mean_val:.1f}')
        plt.legend()
        
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        plt.savefig(output_path, dpi=300, bbox_inches='tight')
        plt.close()
        print(f"  Generat: {os.path.basename(output_path)} ({count} registres)")
        
    except Exception as e:
        print(f"  ERROR creant gràfic {title}: {e}")

def main():
    print("="*80)
    print("GENERANT HISTOGRAMES DE IAS (Threshold, 850ft, 1500ft)")
    print("="*80)

    input_csv = "Outputs/ias_analysis.csv"
    output_dir = "Outputs/plots"
    
    if not os.path.exists(input_csv):
        print(f"  AVÍS: No s'ha trobat {input_csv}. Saltant gràfics IAS.")
        return

    try:
        df = pd.read_csv(input_csv)
        print(f"  Carregats {len(df)} registres d'anàlisi IAS.")
        
        # 1. IAS at Threshold
        create_histogram(df, 'ias_thr', "Distribució IAS al Llindar", 
                         os.path.join(output_dir, "ias_histogram_thr.png"), color='#3498db') # Blue
                         
        # 2. IAS at 850 ft
        create_histogram(df, 'ias_850', "Distribució IAS a 850 ft", 
                         os.path.join(output_dir, "ias_histogram_850.png"), color='#2ecc71') # Green
                         
        # 3. IAS at 1500 ft
        create_histogram(df, 'ias_1500', "Distribució IAS a 1500 ft", 
                         os.path.join(output_dir, "ias_histogram_1500.png"), color='#9b59b6') # Purple

        # 4. IAS at 3500 ft (Extra)
        create_histogram(df, 'ias_3500', "Distribució IAS a 3500 ft", 
                         os.path.join(output_dir, "ias_histogram_3500.png"), color='#e67e22') # Orange

        # 5. Altitude at Threshold (NEW) - Filtered 0-500ft
        create_histogram(df, 'alt_thr_ft', "Distribució Alçada al Llindar", 
                         os.path.join(output_dir, "alt_histogram_thr.png"), 
                         color='#e74c3c', xlabel="Alçada (peus)", min_val=0, max_val=500)

    except Exception as e:
        print(f"  ERROR general: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()
