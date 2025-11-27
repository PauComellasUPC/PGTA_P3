import pandas as pd
from functions.ias_functions import (
    extract_IAS_by_altitude,
    extract_IAS_by_altitude_single_line,
    save_results_csv,
    calculate_ias_coverage_stats
)
from functions.load_and_join_radar import join_plan_radar, load_departures_all


def main_IAS():
    path_plan = "Inputs/P3_DEP_LEBL.xlsx"
    path_rad = "Inputs/P3_04h_08h.csv"
    output_csv = "Outputs/IAS_altitudes.csv"
    output_stats_csv = "Outputs/IAS_statistics.csv"

    # Cargar plan completo para saber totales esperados
    df_plan_all = load_departures_all(path_plan)
    
    # --- 24L ---
    total_24L = len(df_plan_all[df_plan_all["PistaDesp"] == "LEBL-24L"])
    df_24L = join_plan_radar(path_plan, path_rad, runway="LEBL-24L")
    df_24L_stats = extract_IAS_by_altitude_single_line(df_24L)
    
    stats_24L = calculate_ias_coverage_stats(df_24L_stats, total_24L, "LEBL-24L")

    # --- 06R ---
    total_06R = len(df_plan_all[df_plan_all["PistaDesp"] == "LEBL-06R"])
    df_06R = join_plan_radar(path_plan, path_rad, runway="LEBL-06R")
    df_06R_stats = extract_IAS_by_altitude_single_line(df_06R)
    
    stats_06R = calculate_ias_coverage_stats(df_06R_stats, total_06R, "LEBL-06R")

    # Concatenar resultados de vuelos
    df_all = pd.concat([df_06R_stats, df_24L_stats], ignore_index=True)
    save_results_csv(df_all, output_csv)
    
    # Guardar estadísticas
    df_stats = pd.DataFrame([stats_24L, stats_06R])
    df_stats.to_csv(output_stats_csv, index=False)

    # Print summary of results
    print("\n" + "="*80)
    print("RESUMEN DE RESULTADOS IAS POR ALTITUD")
    print("="*80)
    print(f"Total de registros guardados: {len(df_all)}")
    print(f"Archivo de salida datos: {output_csv}")
    print(f"Archivo de salida estadísticas: {output_stats_csv}")
    
    print("\n--- ESTADÍSTICAS DE COBERTURA ---")
    # Mostrar de forma legible
    for stats in [stats_24L, stats_06R]:
        print(f"\nPista: {stats['Runway']}")
        print(f"  Esperados (Plan): {stats['Total_Expected_Plan']}")
        print(f"  Encontrados (Radar): {stats['Matched_with_Radar']} ({stats['Match_Percentage']}%)")
        print(f"  Faltantes (No Radar): {stats['Missing_from_Radar']}")
        
        print("  Detalle por altitud (sobre los encontrados):")
        for k, v in stats.items():
            if "_Valid_Pct" in k:
                alt_label = k.replace("_Valid_Pct", "")
                valid_count = stats.get(f"{alt_label}_Valid", 0)
                print(f"    {alt_label}: {valid_count} válidos ({v}%)")

    print("\n" + "="*80)

if __name__ == "__main__":
    main_IAS()