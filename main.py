import sys
import os
import time
import webbrowser
import shutil

import warnings
# Suppress FutureWarnings as requested
warnings.simplefilter(action='ignore', category=FutureWarning)

import pandas as pd
from functions.geo_utils import add_xy_to_dataframe

sys.path.append(os.path.dirname(__file__))

from scripts import generate_starts
from scripts import analyze_violations
from scripts import analyze_turns
from scripts import analyze_ias
from scripts import analyze_noise_monitor
from scripts import create_advanced_interactive_map
from scripts import generate_reports
from scripts import create_separation_plot
from scripts import create_turn_altitude_histogram
from scripts import create_ias_histograms

def generate_html_dashboard():
    
    try:
        shutil.copy2('Inputs/eetac-positiu-p3005.png', 'eetac-positiu-p3005.png')
    except Exception:
        pass

    html_content = """
    <!DOCTYPE html>
    <html>
    <head>
        <title>PGTA Project 3 - Analysis Dashboard</title>
        <style>
            body { font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; margin: 0; background-color: #f5f7fa; color: #333; }
            .container { max-width: 1200px; margin: 0 auto; padding: 20px; }
            header { background-color: #2c3e50; color: white; padding: 20px 0; margin-bottom: 30px; box-shadow: 0 2px 5px rgba(0,0,0,0.1); position: relative; }
            header .container { display: flex; justify-content: space-between; align-items: center; }
            .logo { position: absolute; top: 10px; right: 20px; height: 60px; width: auto; filter: drop-shadow(0 2px 4px rgba(0,0,0,0.2)); padding: 5px; }
            h1 { margin: 0; font-size: 24px; }
            .timestamp { font-size: 14px; opacity: 0.8; }
            h2 { color: #2c3e50; border-bottom: 2px solid #3498db; padding-bottom: 10px; margin-top: 40px; }
            .grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(300px, 1fr)); gap: 20px; margin-top: 20px; }
            .card { background: #fff; border-radius: 8px; box-shadow: 0 2px 10px rgba(0,0,0,0.05); padding: 20px; transition: transform 0.2s; }
            .card:hover { transform: translateY(-5px); box-shadow: 0 5px 15px rgba(0,0,0,0.1); }
            .card h3 { margin-top: 0; color: #34495e; }
            .card p { color: #7f8c8d; font-size: 14px; margin-bottom: 20px; }
            .btn { display: inline-block; padding: 10px 20px; background-color: #3498db; color: white; text-decoration: none; border-radius: 4px; font-weight: 500; transition: background 0.2s; }
            .btn:hover { background-color: #2980b9; }
            .btn-secondary { background-color: #95a5a6; }
            .btn-secondary:hover { background-color: #7f8c8d; }
            .img-container { margin-top: 15px; border-radius: 4px; overflow: hidden; border: 1px solid #eee; }
            img { width: 100%; height: auto; display: block; }
            footer { text-align: center; margin-top: 50px; padding: 20px; color: #7f8c8d; font-size: 12px; }
        </style>
    </head>
    <body>
        <header>
            <div class="container">
                <div>
                    <h1>PGTA Project 3 - Analysis Dashboard</h1>
                    <span class="timestamp">Generated: """ + time.strftime("%Y-%m-%d %H:%M:%S") + """</span>
                </div>
                <img src="eetac-positiu-p3005.png" alt="EETAC Logo" class="logo">
            </div>
        </header>
        
        <div class="container">
            
            <h2>1. Interactive Maps</h2>
            <div class="grid">
                <div class="card">
                    <h3>Interactive Map (Folium)</h3>
                    <p>Detailed interactive map showing flight trajectories, turn points, and noise monitor location.</p>
                    <a href="Outputs/interactive_map.html" class="btn" target="_blank">Open Map</a>
                </div>
                <div class="card">
                    <h3>Turn Starts (Google Earth)</h3>
                    <p>KML file containing detected turn start points for visualization in Google Earth.</p>
                    <a href="Outputs/turn_starts.kml" class="btn btn-secondary">Download KML</a>
                </div>
            </div>
            
            <h2>2. Analysis Reports</h2>
            <div class="grid">
                <div class="card">
                    <h3>Violations Analysis</h3>
                    <p>Detailed analysis of separation violations (Radar, Wake Turbulence) and LoA compliance.</p>
                    <a href="Outputs/dashboard/violations_summary.html" class="btn" target="_blank">View HTML</a>
                    <br><br>
                    <a href="Outputs/violations_analysis.csv" class="btn btn-secondary">CSV</a>
                    <a href="Outputs/violations_analysis.xlsx" class="btn btn-secondary">Excel</a>
                </div>
                <div class="card">
                    <h3>Turn Analysis</h3>
                    <p>Detection of turn start events, including altitude, heading, and distance from BCN radial.</p>
                    <a href="Outputs/turns_analysis.csv" class="btn btn-secondary">CSV</a>
                    <a href="Outputs/turns_analysis.xlsx" class="btn btn-secondary">Excel</a>
                </div>
                <div class="card">
                    <h3>IAS Analysis</h3>
                    <p>Analysis of Indicated Air Speed and Altitude at specific points (850ft, 1500ft, THR).</p>
                    <a href="Outputs/dashboard/ias_statistics.html" class="btn" target="_blank">View HTML</a>
                    <br><br>
                    <a href="Outputs/ias_analysis.csv" class="btn btn-secondary">CSV</a>
                    <a href="Outputs/ias_analysis.xlsx" class="btn btn-secondary">Excel</a>
                </div>
                <div class="card">
                    <h3>Noise Monitor</h3>
                    <p>Analysis of aircraft distance to the noise monitor and altitude at closest point.</p>
                    <a href="Outputs/noise_monitor_analysis.csv" class="btn btn-secondary">CSV</a>
                    <a href="Outputs/noise_monitor_analysis.xlsx" class="btn btn-secondary">Excel</a>
                </div>
                <div class="card">
                    <h3>Master Events</h3>
                    <p>Complete dataset with all flight events and calculated metrics.</p>
                    <a href="Outputs/master_events.csv" class="btn btn-secondary">CSV</a>
                    <a href="Outputs/master_events.xlsx" class="btn btn-secondary">Excel</a>
                </div>
                <div class="card">
                    <h3>Summary Statistics</h3>
                    <p>Aggregated statistics and summary metrics for all flights.</p>
                    <a href="Outputs/dashboard/summary_statistics.html" class="btn" target="_blank">View HTML</a>
                    <br><br>
                    <a href="Outputs/summary_statistics.csv" class="btn btn-secondary">CSV</a>
                    <a href="Outputs/summary_statistics.xlsx" class="btn btn-secondary">Excel</a>
                </div>
                <div class="card">
                    <h3>Runway Statistics</h3>
                    <p>Aggregated statistics by runway (24L and 06R).</p>
                    <a href="Outputs/dashboard/runway_statistics.html" class="btn" target="_blank">View HTML</a>
                    <br><br>
                    <a href="Outputs/dashboard/agg_runway_stats.csv" class="btn btn-secondary">CSV</a>
                    <a href="Outputs/dashboard/agg_runway_stats.xlsx" class="btn btn-secondary">Excel</a>
                </div>
                <div class="card">
                    <h3>Violation Facts</h3>
                    <p>Detailed fact table of all detected violations.</p>
                    <a href="Outputs/dashboard/violation_facts.html" class="btn" target="_blank">View HTML</a>
                    <br><br>
                    <a href="Outputs/dashboard/fact_violations.csv" class="btn btn-secondary">CSV</a>
                    <a href="Outputs/dashboard/fact_violations.xlsx" class="btn btn-secondary">Excel</a>
                </div>
            </div>
            
            <h2>3. Visualizations</h2>
            <div class="grid">
    
                <div class="card">
                    <h3>Evolució de Separació</h3>
                    <div class="img-container">
                        <a href="Outputs/plots/separation_evolution.png" target="_blank">
                            <img src="Outputs/plots/separation_evolution.png" alt="Evolució de Separació">
                        </a>
                    </div>
                </div>

                <div class="card">
                    <h3>Alçada Inici Viratge</h3>
                    <div class="img-container">
                        <a href="Outputs/plots/turn_altitude_histogram.png" target="_blank">
                            <img src="Outputs/plots/turn_altitude_histogram.png" alt="Alçada Inici Viratge">
                        </a>
                    </div>
                </div>

                <div class="card">
                    <h3>IAS al Llindar</h3>
                    <div class="img-container">
                        <a href="Outputs/plots/ias_histogram_thr.png" target="_blank">
                            <img src="Outputs/plots/ias_histogram_thr.png" alt="IAS Thr">
                        </a>
                    </div>
                </div>

                <div class="card">
                    <h3>Alçada al Llindar</h3>
                    <div class="img-container">
                        <a href="Outputs/plots/alt_histogram_thr.png" target="_blank">
                            <img src="Outputs/plots/alt_histogram_thr.png" alt="Alçada Thr">
                        </a>
                    </div>
                </div>

                <div class="card">
                    <h3>IAS a 850 ft</h3>
                    <div class="img-container">
                        <a href="Outputs/plots/ias_histogram_850.png" target="_blank">
                            <img src="Outputs/plots/ias_histogram_850.png" alt="IAS 850ft">
                        </a>
                    </div>
                </div>

                <div class="card">
                    <h3>IAS a 1500 ft</h3>
                    <div class="img-container">
                        <a href="Outputs/plots/ias_histogram_1500.png" target="_blank">
                            <img src="Outputs/plots/ias_histogram_1500.png" alt="IAS 1500ft">
                        </a>
                    </div>
                </div>

                <div class="card">
                    <h3>Noise Compliance Bar</h3>
    """
    
    # Add plots if they exist (skip already added ones)
    plots_dir = "Outputs/plots"
    existing_cards = [
        "separation_evolution.png", 
        "turn_altitude_histogram.png", 
        "ias_histogram_thr.png", 
        "alt_histogram_thr.png", 
        "ias_histogram_850.png", 
        "ias_histogram_1500.png"
    ]
    
    if os.path.exists(plots_dir):
        plot_files = sorted([f for f in os.listdir(plots_dir) if f.endswith(".png")])
        for file in plot_files:
            if file in existing_cards:
                continue
                
            html_content += f"""
                <div class="card">
                    <h3>{file.replace('.png', '').replace('_', ' ').title()}</h3>
                    <div class="img-container">
                        <a href="Outputs/plots/{file}" target="_blank">
                            <img src="Outputs/plots/{file}" alt="{file}">
                        </a>
                    </div>
                </div>
                """
                
    html_content += """
            </div>
        </div>
        
        <footer>
            PGTA Project 3 Analysis Pipeline | Developed by Pau Comellas & Joan Pérez
        </footer>
    </body>
    </html>
    """
    
    with open("dashboard.html", "w", encoding="utf-8") as f:
        f.write(html_content)
    
    print(f"Dashboard generated: {os.path.abspath('dashboard.html')}")
    return "dashboard.html"

def main():
    start_time = time.time()
    print("="*80)
    print("PGTA PROJECT 3 - MAIN ANALYSIS PIPELINE")
    print("="*80)
    
    #=== TIME INTERVAL SELECTION ===
    print("\n>>> TIME INTERVAL SELECTION")
    try:
        start_hour_input = input("Enter start hour (0-24) [default: 4]: ").strip()
        start_hour = int(start_hour_input) if start_hour_input else 4
        
        end_hour_input = input("Enter end hour (0-24) [default: 8]: ").strip()
        end_hour = int(end_hour_input) if end_hour_input else 8
        
        if start_hour < 0 or start_hour > 24 or end_hour < 0 or end_hour > 24:
            raise ValueError("Hours must be between 0 and 24")
            
        print(f"Selected interval: {start_hour:02d}h - {end_hour:02d}h")
        
    except ValueError as e:
        print(f"Invalid input: {e}. Using default interval 04h-08h.")
        start_hour = 4
        end_hour = 8

    # Define file mapping (start_h, end_h) -> filename
    # Assuming standard partitioning
    file_intervals = [
        (0, 4, "P3_00h_04h.csv"),
        (4, 8, "P3_04h_08h.csv"),
        (8, 12, "P3_08h_12h.csv"),
        (12, 16, "P3_12h_16h.csv"),
        (16, 20, "P3_16h_20h.csv"),
        (20, 24, "P3_20h_00h.csv")
    ]
    
    selected_files = []
    for f_start, f_end, fname in file_intervals:
        # Check overlap: max(start1, start2) < min(end1, end2)
        if max(start_hour, f_start) < min(end_hour, f_end):
            selected_files.append(fname)
            
    if not selected_files:
        print(f"Error: No data files found for interval {start_hour}-{end_hour}. Exiting.")
        return

    print(f"Required files: {selected_files}")
    
    # Process and merge files
    dfs = []
    print("Loading and merging data...")
    for fname in selected_files:
        fpath = os.path.join("Inputs", fname)
        if os.path.exists(fpath):
            print(f"  - Reading {fname}...")
            # Use chunks or low_memory=False? Data fits in memory.
            try:
                # Use sep=';' and decimal=',' as determined from error message
                df = pd.read_csv(fpath, low_memory=False, sep=';', decimal=',') 
            except Exception as e:
                print(f"    Error reading {fname}: {e}")
                continue
            dfs.append(df)
        else:
            print(f"  Warning: File {fname} not found in Inputs/ folder.")
            
    if not dfs:
        print("Error: No data loaded. Exiting.")
        return

    df_combined = pd.concat(dfs, ignore_index=True)
    print(f"Total records loaded: {len(df_combined)}")
    
    # Add X/Y coordinates
    # df_combined likely has LAT/LON. Check casing.
    # Output of Step 33 showed "LAT;LON" uppercase.
    print("Calculating stereographic projection (X/Y)...")
    if 'LAT' in df_combined.columns and 'LON' in df_combined.columns:
        df_combined = add_xy_to_dataframe(df_combined, lat_col='LAT', lon_col='LON', x_col='X', y_col='Y')
    else:
        print("Warning: LAT/LON columns not found. Cannot calculate X/Y.")
        # Proceed anyway? Scripts might fail or try to recalc.
    
    # Filter by time strictness?
    # The files cover 4h blocks. If user asks for 5-7, we have 4-8 loaded.
    # We could filter rows here, OR just let the analyses run on the loaded chunks.
    # User prompt said "choose an interval... code must read the required files".
    # Usually implies getting the relevant chunks is enough. 
    # But filtering to exact interval is nicer.
    # Let's start with just loading the files. Filtering by exact time might cut off valid trajectories.
    # So we'll keep the full chunks.
    
    current_radar_path = os.path.join("Inputs", "P3_current_run.csv")
    print(f"Saving merged dataset to {current_radar_path}...")
    df_combined.to_csv(current_radar_path, index=False, sep=';', decimal=',')
    
    try:
        # 1. Generate Starts
        print("\n>>> STEP 1: GENERATE FLIGHT STARTS")
        generate_starts.main(radar_path=current_radar_path)
        
        # 2. Analyze Violations
        print("\n>>> STEP 2: ANALYZE VIOLATIONS")
        analyze_violations.main(radar_path=current_radar_path)
        
        # 3. Analyze Turns
        print("\n>>> STEP 3: ANALYZE TURNS")
        analyze_turns.main(radar_path=current_radar_path)
        
        # 4. Analyze IAS
        print("\n>>> STEP 4: ANALYZE IAS")
        analyze_ias.main(radar_path=current_radar_path)
        
        # 5. Analyze Noise Monitor
        print("\n>>> PAS 5: ANÀLISI MONITOR DE SOROLL")
        analyze_noise_monitor.main(radar_path=current_radar_path)
        
        # 6. Create Separation Plot (NEW)
        print("\n>>> PAS 6: GENERAR GRÀFIC DE SEPARACIÓ")
        create_separation_plot.main()

        # 6.5 Create Turn Altitude Histogram (NEW)
        print("\n>>> PAS 6.5: GENERAR HISTOGRAMA ALÇADA VIRATGE")
        create_turn_altitude_histogram.main()

        # 6.6 Create IAS Histograms (NEW)
        print("\n>>> PAS 6.6: GENERAR HISTOGRAMES IAS")
        create_ias_histograms.main()
        
        # 9. Create Map
        print("\n>>> PAS 7: GENERAR MAPA INTERACTIU")
        create_advanced_interactive_map.main(radar_path=current_radar_path)
        
        # 7. Generate Reports
        print("\n>>> STEP 7: GENERATE REPORTS")
        # generate_reports usually reads OUTPUT csvs, so no change needed
        generate_reports.main()
        
        # 7.5. Generate Filtered Noise Visualizations
        print("\n>>> STEP 7.5: GENERATE FILTERED NOISE VISUALIZATIONS")
        import scripts.create_filtered_plots as filtered_plots
        filtered_plots.main()
        
        # 8. Convert CSV to XLSX
        print("\n>>> STEP 8: CONVERT CSV TO XLSX")
        import scripts.convert_csv_to_xlsx as convert_xlsx
        convert_xlsx.main()
        
        # 9. Generate HTML Reports
        print("\n>>> STEP 9: GENERATE HTML REPORTS")
        import scripts.generate_html_reports as html_reports
        html_reports.main()
        
        # 10. Generate Dashboard
        print("\n>>> PAS 10: GENERAR DASHBOARD")
        dashboard_path = generate_html_dashboard()
        
        elapsed = time.time() - start_time
        print("\n" + "="*80)
        print(f"PIPELINE COMPLETE in {elapsed:.1f} seconds")
        print(f"Dashboard available at: {dashboard_path}")
        print("="*80)
        
        # Optional: Open dashboard
        # webbrowser.open(dashboard_path)
        
    except Exception as e:
        print(f"\nERROR IN PIPELINE: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()
