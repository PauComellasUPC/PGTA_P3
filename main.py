import sys
import os
import time
import webbrowser
import shutil

# Import scripts
# Ensure we can import from scripts directory
sys.path.append(os.path.dirname(__file__))

from scripts import generate_starts
from scripts import analyze_violations
from scripts import analyze_turns
from scripts import analyze_ias
from scripts import analyze_noise_monitor
from scripts import create_advanced_interactive_map
from scripts import generate_reports

def generate_html_dashboard():
    """Generate a simple HTML dashboard linking to all outputs."""
    
    # Copy logo to root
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
    """
    
    # Add plots if they exist (skip first 2 which are old boxplots)
    plots_dir = "Outputs/plots"
    if os.path.exists(plots_dir):
        plot_files = sorted([f for f in os.listdir(plots_dir) if f.endswith(".png")])
        for file in plot_files:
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
    
    try:
        # 1. Generate Starts
        print("\n>>> STEP 1: GENERATE FLIGHT STARTS")
        generate_starts.main()
        
        # 2. Analyze Violations
        print("\n>>> STEP 2: ANALYZE VIOLATIONS")
        analyze_violations.main()
        
        # 3. Analyze Turns
        print("\n>>> STEP 3: ANALYZE TURNS")
        analyze_turns.main()
        
        # 4. Analyze IAS
        print("\n>>> STEP 4: ANALYZE IAS")
        analyze_ias.main()
        
        # 5. Analyze Noise Monitor
        print("\n>>> STEP 5: ANALYZE NOISE MONITOR")
        analyze_noise_monitor.main()
        
        # 6. Generate Maps
        print("\n>>> STEP 6: GENERATE MAPS")
        create_advanced_interactive_map.main()
        
        # 7. Generate Reports
        print("\n>>> STEP 7: GENERATE REPORTS")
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
        print("\n>>> STEP 10: GENERATE DASHBOARD")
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
