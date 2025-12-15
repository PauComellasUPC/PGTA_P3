"""
generate_html_reports.py - Generate interactive HTML visualizations for statistics
Proyecto 3 - PGTA

Creates visually appealing HTML reports for:
- Summary Statistics
- Runway Statistics  
- Violation Facts
"""

import pandas as pd
import json
import os
import shutil
import sys

# Ensure we can import from functions
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from functions.violation_summary import summarize_violations

def copy_logo():
    """Copy logo to dashboard directory"""
    source = 'Inputs/eetac-positiu-p3005.png'
    dest = 'Outputs/dashboard/eetac-positiu-p3005.png'
    try:
        if os.path.exists(source):
            os.makedirs(os.path.dirname(dest), exist_ok=True)
            shutil.copy2(source, dest)
            print(f"✓ Logo copied to: {dest}")
            return True
        else:
            print(f"⚠ Logo not found at: {source}")
            return False
    except Exception as e:
        print(f"⚠ Error copying logo: {e}")
        return False

def create_html_header(title, bg_color1, bg_color2):
    """Create HTML header with styling"""
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{title}</title>
    <script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.0/dist/chart.umd.min.js"></script>
    <style>
        * {{ margin: 0; padding: 0; box-sizing: border-box; }}
        body {{ 
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            background: linear-gradient(135deg, {bg_color1} 0%, {bg_color2} 100%);
            padding: 20px;
            min-height: 100vh;
        }}
        .container {{ 
            max-width: 1400px; margin: 0 auto; background: white;
            border-radius: 20px; box-shadow: 0 20px 60px rgba(0,0,0,0.3);
        }}
        .header {{ 
            background: linear-gradient(135deg, {bg_color1} 0%, {bg_color2} 100%);
            color: white; padding: 40px; text-align: center; border-radius: 20px 20px 0 0;
            position: relative;
        }}
        .logo {{
            position: absolute;
            top: 20px;
            right: 20px;
            height: 80px;
            width: auto;
            filter: drop-shadow(0 2px 4px rgba(0,0,0,0.2));
            padding: 5px;
        }}
        .header h1 {{ font-size: 2.5em; margin-bottom: 10px; }}
        .content {{ padding: 40px; }}
        .metrics {{ 
            display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 20px; margin-bottom: 40px;
        }}
        .metric-card {{ 
            background: linear-gradient(135deg, #f5f7fa 0%, #c3cfe2 100%);
            padding: 25px; border-radius: 15px; box-shadow: 0 4px 15px rgba(0,0,0,0.1);
        }}
        .metric-card h3 {{ color: {bg_color1}; font-size: 0.9em; text-transform: uppercase; }}
        .metric-card .value {{ font-size: 2.2em; font-weight: bold; color: #2d3748; }}
        .metric-card .subvalue {{ font-size: 0.85em; color: #718096; margin-top: 5px; }}
        table {{ 
            width: 100%; border-collapse: collapse; margin-top: 20px;
            box-shadow: 0 2px 10px rgba(0,0,0,0.1); border-radius: 10px; overflow: hidden;
        }}
        thead {{ background: linear-gradient(135deg, {bg_color1} 0%, {bg_color2} 100%); color: white; }}
        th {{ padding: 12px; text-align: left; font-size: 0.85em; text-transform: uppercase; }}
        td {{ padding: 10px; border-bottom: 1px solid #e2e8f0; }}
        tbody tr:hover {{ background-color: #f7fafc; }}
        tbody tr:nth-child(even) {{ background-color: #f8f9fa; }}
        .chart-container {{ 
            position: relative; height: 400px; margin: 30px 0;
            padding: 20px; border-radius: 15px; box-shadow: 0 4px 15px rgba(0,0,0,0.1);
        }}
        .badge {{ 
            display: inline-block; padding: 4px 12px; border-radius: 12px;
            font-size: 0.85em; font-weight: 600;
        }}
        .badge-success {{ background-color: #c6f6d5; color: #22543d; }}
        .badge-warning {{ background-color: #feebc8; color: #7c2d12; }}
        .badge-danger {{ background-color: #fed7d7; color: #742a2a; }}
        .section {{ margin-bottom: 40px; }}
        .section h2 {{ 
            color: #2d3748; font-size: 1.8em; margin-bottom: 20px;
            padding-bottom: 10px; border-bottom: 3px solid {bg_color1};
        }}
    </style>
</head>
<body>
"""


def generate_summary_statistics_html():
    """Generate interactive HTML for summary statistics"""
    print("Generating summary statistics HTML...")
    
    # Load data
    df = pd.read_csv('Outputs/summary_statistics.csv')
    
    # Extract key metrics
    by_zone = df[df['category'] == 'by_zone'].copy()
    by_runway = df[df['category'] == 'by_runway'].copy()
    by_violation = df[df['category'] == 'by_violation_type'].copy()
    
    # Calculate totals
    total_pairs = int(by_zone['pairs_analyzed'].sum()) if 'pairs_analyzed' in by_zone.columns else 0
    total_radar = int(by_zone['radar_violations'].sum()) if 'radar_violations' in by_zone.columns else 0
    total_wake = int(by_zone['wake_violations'].sum()) if 'wake_violations' in by_zone.columns else 0
    
    # Start HTML
    html = create_html_header("Summary Statistics - LEBL", "#667eea", "#764ba2")
    html += '<div class="container"><div class="header">'
    html += '<img src="eetac-positiu-p3005.png" alt="EETAC Logo" class="logo">'
    html += '<h1>Summary Statistics</h1>'
    html += '<p>LEBL Departure Analysis - Flight Pair Separation</p></div><div class="content">'
    
    # Metrics cards
    html += '<div class="metrics">'
    html += f'<div class="metric-card"><h3>Total Flight Pairs</h3><div class="value">{total_pairs}</div><div class="subvalue">Analyzed pairs</div></div>'
    html += f'<div class="metric-card"><h3>Radar Violations</h3><div class="value">{total_radar}</div><div class="subvalue">{(total_radar/total_pairs*100 if total_pairs > 0 else 0):.1f}% of total</div></div>'
    html += f'<div class="metric-card"><h3>Wake Violations</h3><div class="value">{total_wake}</div><div class="subvalue">{(total_wake/total_pairs*100 if total_pairs > 0 else 0):.1f}% of total</div></div>'
    html += '</div>'
    
    # Runway table
    html += '<div class="section"><h2>Statistics by Runway</h2><table><thead><tr>'
    html += '<th>Runway</th><th>Pairs</th><th>TWR Dist (NM)</th><th>TMA Dist (NM)</th><th>Violations</th>'
    html += '</tr></thead><tbody>'
    
    for _, row in by_runway.iterrows():
        runway = row['subcategory']
        pairs = int(row['total_pairs']) if pd.notna(row['total_pairs']) else 0
        twr_mean = f"{row['twr_distance_mean']:.2f}" if pd.notna(row['twr_distance_mean']) else 'N/A'
        tma_mean = f"{row['tma_distance_mean']:.2f}" if pd.notna(row['tma_distance_mean']) else 'N/A'
        viols = int(row['radar_twr_violations'] + row['radar_tma_violations']) if pd.notna(row['radar_twr_violations']) else 0
        badge_class = 'badge-danger' if viols > 0 else 'badge-success'
        
        html += f'<tr><td><strong>{runway}</strong></td><td>{pairs}</td><td>{twr_mean}</td><td>{tma_mean}</td>'
        html += f'<td><span class="badge {badge_class}">{viols}</span></td></tr>'
    
    html += '</tbody></table></div></div></div></body></html>'
    
    # Save
    output_path = 'Outputs/dashboard/summary_statistics.html'
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(html)
    
    print(f"✓ Generated: {output_path}")


def generate_runway_statistics_html():
    """Generate interactive HTML for runway statistics"""
    print("Generating runway statistics HTML...")
    
    # Load data
    df = pd.read_csv('Outputs/dashboard/agg_runway_stats.csv')
    
    # Start HTML
    html = create_html_header("Runway Statistics - LEBL", "#f093fb", "#f5576c")
    html += '<div class="container"><div class="header">'
    html += '<img src="eetac-positiu-p3005.png" alt="EETAC Logo" class="logo">'
    html += '<h1>Runway Statistics</h1>'
    html += '<p>LEBL Departure Analysis - Runway Performance</p></div><div class="content">'
    
    # Metrics cards for each runway
    html += '<div class="metrics">'
    for _, row in df.iterrows():
        runway = row['runway_1']
        pairs = int(row['twr_distance_nm_count']) if pd.notna(row['twr_distance_nm_count']) else 0
        twr_mean = f"{row['twr_distance_nm_mean']:.2f}" if pd.notna(row['twr_distance_nm_mean']) else 'N/A'
        
        html += f'<div class="metric-card"><h3>{runway}</h3>'
        html += f'<div class="value">{pairs}</div><div class="subvalue">Pairs | TWR: {twr_mean} NM</div></div>'
    html += '</div>'
    
    # Detailed table
    html += '<div class="section"><h2>Detailed Statistics</h2><table><thead><tr>'
    html += '<th>Runway</th><th>Pairs</th><th>TWR Mean</th><th>TWR Std</th><th>TMA Mean</th><th>Violations</th>'
    html += '</tr></thead><tbody>'
    
    for _, row in df.iterrows():
        runway = row['runway_1']
        pairs = int(row['twr_distance_nm_count']) if pd.notna(row['twr_distance_nm_count']) else 0
        twr_mean = f"{row['twr_distance_nm_mean']:.2f}" if pd.notna(row['twr_distance_nm_mean']) else 'N/A'
        twr_std = f"{row['twr_distance_nm_std']:.2f}" if pd.notna(row['twr_distance_nm_std']) else 'N/A'
        tma_mean = f"{row['tma_distance_nm_mean']:.2f}" if pd.notna(row['tma_distance_nm_mean']) else 'N/A'
        viols = int(row['radar_violation_twr_sum'] + row['radar_violation_tma_sum']) if pd.notna(row['radar_violation_twr_sum']) else 0
        
        html += f'<tr><td><strong>{runway}</strong></td><td>{pairs}</td><td>{twr_mean}</td>'
        html += f'<td>{twr_std}</td><td>{tma_mean}</td><td>{viols}</td></tr>'
    
    html += '</tbody></table></div></div></div></body></html>'
    
    # Save
    output_path = 'Outputs/dashboard/runway_statistics.html'
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(html)
    
    print(f"✓ Generated: {output_path}")


def generate_violation_facts_html():
    """Generate interactive HTML for violation facts"""
    print("Generating violation facts HTML...")
    
    # Load data
    df = pd.read_csv('Outputs/dashboard/fact_violations.csv')
    
    # Calculate metrics
    total_pairs = len(df)
    radar_viols = df[['radar_violation_twr', 'radar_violation_tma']].any(axis=1).sum()
    loa_viols = int(df['loa_violation'].sum())
    
    # Start HTML
    html = create_html_header("Violation Facts - LEBL", "#4facfe", "#00f2fe")
    html += '<div class="container"><div class="header">'
    html += '<img src="eetac-positiu-p3005.png" alt="EETAC Logo" class="logo">'
    html += '<h1>Violation Facts</h1>'
    html += '<p>LEBL Departure Analysis - Detailed Violations</p></div><div class="content">'
    
    # Metrics
    html += '<div class="metrics">'
    html += f'<div class="metric-card"><h3>Total Pairs</h3><div class="value">{total_pairs}</div></div>'
    html += f'<div class="metric-card"><h3>Radar Violations</h3><div class="value">{radar_viols}</div><div class="subvalue">{(radar_viols/total_pairs*100):.1f}%</div></div>'
    html += f'<div class="metric-card"><h3>LOA Violations</h3><div class="value">{loa_viols}</div><div class="subvalue">{(loa_viols/total_pairs*100):.1f}%</div></div>'
    html += '</div>'
    
    # Violations table (all rows)
    html += '<div class="section"><h2>Violation Records (All Flights)</h2><table><thead><tr>'
    html += '<th>Callsign 1</th><th>Callsign 2</th><th>Time</th><th>TWR Dist</th><th>Radar</th><th>LOA</th><th>Runway</th>'
    html += '</tr></thead><tbody>'
    
    for _, row in df.iterrows():
        has_radar = row['radar_violation_twr'] or row['radar_violation_tma']
        has_loa = row['loa_violation']
        row_style = ' style="background-color: #fff5f5;"' if (has_radar or has_loa) else ''
        
        cs1 = row['callsign_1']
        cs2 = row['callsign_2']
        time = row['atot'] if pd.notna(row['atot']) else 'N/A'
        dist = f"{row['twr_distance_nm']:.2f}" if pd.notna(row['twr_distance_nm']) else 'N/A'
        radar_badge = '<span class="badge badge-danger">✓</span>' if has_radar else '<span class="badge badge-success">✗</span>'
        loa_badge = '<span class="badge badge-warning">✓</span>' if has_loa else '<span class="badge badge-success">✗</span>'
        runway = row['runway_1']
        
        html += f'<tr{row_style}><td><strong>{cs1}</strong></td><td><strong>{cs2}</strong></td>'
        html += f'<td>{time}</td><td>{dist}</td><td>{radar_badge}</td><td>{loa_badge}</td><td>{runway}</td></tr>'
    
    html += '</tbody></table></div></div></div></body></html>'
    
    # Save
    output_path = 'Outputs/dashboard/violation_facts.html'
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(html)
    
    print(f"✓ Generated: {output_path}")


def generate_violations_summary_html():
    """Generate interactive HTML for violations summary"""
    print("Generating violations summary HTML...")
    
    # Get stats
    stats = summarize_violations('Outputs/violations_analysis.csv')
    if not stats:
        print("⚠ No stats generated for summary")
        return

    # Start HTML
    html = create_html_header("Violations Summary - LEBL", "#ff9a9e", "#fecfef")
    html += '<div class="container"><div class="header">'
    html += '<img src="eetac-positiu-p3005.png" alt="EETAC Logo" class="logo">'
    html += '<h1>Violations Summary</h1>'
    html += '<p>LEBL Departure Analysis - Comprehensive Report</p></div><div class="content">'
    
    # Section Summary
    html += '<div class="section"><h2>Section Analysis</h2>'
    html += '<div class="metrics">'
    
    if 'section_twr' in stats:
        twr = stats['section_twr']
        html += f'<div class="metric-card"><h3>TWR Section</h3>'
        html += f'<div class="value">{twr["violations"]}</div>'
        html += f'<div class="subvalue">Violations ({twr["percentage"]:.2f}%)</div></div>'
        
    if 'section_tma' in stats:
        tma = stats['section_tma']
        html += f'<div class="metric-card"><h3>TMA Section</h3>'
        html += f'<div class="value">{tma["violations"]}</div>'
        html += f'<div class="subvalue">Violations ({tma["percentage"]:.2f}%)</div></div>'
    html += '</div></div>'
    
    # Distance Stats
    html += '<div class="section"><h2>Distance Statistics</h2><table><thead><tr>'
    html += '<th>Zone</th><th>Count</th><th>Mean (NM)</th><th>P95 (NM)</th><th>Std (NM)</th><th>Min (NM)</th>'
    html += '</tr></thead><tbody>'
    
    if 'twr' in stats.get('overall', {}):
        twr = stats['overall']['twr']
        html += f'<tr><td><strong>TWR</strong></td><td>{twr["count"]}</td><td>{twr["mean_nm"]:.2f}</td>'
        html += f'<td>{twr["p95_nm"]:.2f}</td><td>{twr["std_nm"]:.2f}</td><td>{twr["min_nm"]:.2f}</td></tr>'
        
    if 'tma' in stats.get('overall', {}):
        tma = stats['overall']['tma']
        html += f'<tr><td><strong>TMA</strong></td><td>{tma["count"]}</td><td>{tma["mean_nm"]:.2f}</td>'
        html += f'<td>{tma["p95_nm"]:.2f}</td><td>{tma["std_nm"]:.2f}</td><td>{tma["min_nm"]:.2f}</td></tr>'
    
    html += '</tbody></table></div>'
    
    # Violations by Type
    html += '<div class="section"><h2>Violations by Type</h2><table><thead><tr>'
    html += '<th>Type</th><th>Count</th><th>Percentage</th>'
    html += '</tr></thead><tbody>'
    
    for vtype, data in stats.get('by_violation_type', {}).items():
        html += f'<tr><td><strong>{vtype}</strong></td><td>{data["count"]}</td><td>{data["percentage"]:.1f}%</td></tr>'
        
    html += '</tbody></table></div>'
    
    html += '</div></div></body></html>'
    
    # Save
    output_path = 'Outputs/dashboard/violations_summary.html'
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(html)
    
    print(f"✓ Generated: {output_path}")


def generate_top_noise_flights_html():
    """Generate HTML report for top 50 flights closest to noise monitor"""
    print("Generating top 50 noise flights HTML...")
    
    # Load noise data
    noise_path = 'Outputs/noise_monitor_analysis.csv'
    plan_path = 'Inputs/P3_DEP_LEBL.xlsx'
    
    if not os.path.exists(noise_path):
        print(f"⚠ {noise_path} not found")
        return
    
    df_noise = pd.read_csv(noise_path)
    df_plan = pd.read_excel(plan_path)
    
    # Apply geographic filter
    print("  Applying geographic filter...")
    import constants
    from functions.geo_utils import point_in_quadrilateral
    
    radar_path = "Inputs/P3_04h_08h_with_xy.csv"
    df_radar = pd.read_csv(radar_path)
    
    # Normalize callsigns
    if 'Indicativo' in df_radar.columns:
        df_radar['callsign_norm'] = df_radar['Indicativo'].astype(str).str.strip().str.upper()
    elif 'callsign' in df_radar.columns:
        df_radar['callsign_norm'] = df_radar['callsign'].astype(str).str.strip().str.upper()
    else:
        print("  Warning: No callsign column found")
        return
    
    # Get first point for each flight
    valid_callsigns_geo = set()
    for callsign in df_radar['callsign_norm'].dropna().unique():
        flight_data = df_radar[df_radar['callsign_norm'] == callsign].sort_values('Time')
        if len(flight_data) > 0:
            first_point = flight_data.iloc[0]
            if 'LAT' in first_point and 'LON' in first_point:
                lat = first_point['LAT']
                lon = first_point['LON']
                
                if point_in_quadrilateral(lat, lon, constants.VALID_START_SQUARE_CORNERS):
                    valid_callsigns_geo.add(callsign)
    
    # Filter noise data
    df_noise_filtered = df_noise[df_noise['callsign'].isin(valid_callsigns_geo)].copy()
    print(f"  After geographic filter: {len(df_noise_filtered)} flights")
    
    # Merge with plan data
    df_merged = df_noise_filtered.merge(
        df_plan[['Indicativo', 'ProcDesp', 'EstelaRECAT', 'Tipo']].rename(
            columns={'Indicativo': 'callsign', 'ProcDesp': 'SID', 'EstelaRECAT': 'Wake_Cat', 'Tipo': 'Aircraft_Type'}
        ),
        on='callsign',
        how='left'
    )
    
    # Sort by distance and get top 50
    df_top50 = df_merged.sort_values('min_dist_NM').head(50)
    
    # Start HTML
    html = create_html_header("Top 50 Flights - Noise Monitor", "#fa709a", "#fee140")
    html += '<div class="container"><div class="header">'
    html += '<img src="eetac-positiu-p3005.png" alt="EETAC Logo" class="logo">'
    html += '<h1>Top 50 Flights Closest to Noise Monitor</h1>'
    html += '<p>RWY 24L - Ordered by Minimum Distance (with Geographic Filtering)</p></div><div class="content">'
    
    # Metrics
    html += '<div class="metrics">'
    html += f'<div class="metric-card"><h3>Total Analyzed</h3><div class="value">{len(df_noise_filtered)}</div><div class="subvalue">Flights (after filtering)</div></div>'
    html += f'<div class="metric-card"><h3>Closest Flight</h3><div class="value">{df_top50.iloc[0]["min_dist_NM"]:.3f} NM</div><div class="subvalue">{df_top50.iloc[0]["callsign"]}</div></div>'
    html += f'<div class="metric-card"><h3>Mean (Top 50)</h3><div class="value">{df_top50["min_dist_NM"].mean():.3f} NM</div><div class="subvalue">Average distance</div></div>'
    html += '</div>'
    
    # Table
    html += '<div class="section"><h2>Top 50 Flights</h2><table><thead><tr>'
    html += '<th>Rank</th><th>Callsign</th><th>Distance (NM)</th><th>SID</th><th>Wake Cat</th><th>Aircraft Type</th>'
    html += '</tr></thead><tbody>'
    
    for idx, (_, row) in enumerate(df_top50.iterrows(), 1):
        callsign = row['callsign']
        dist = f"{row['min_dist_NM']:.3f}"
        sid = row['SID'] if pd.notna(row['SID']) else 'N/A'
        wake = row['Wake_Cat'] if pd.notna(row['Wake_Cat']) else 'N/A'
        ac_type = row['Aircraft_Type'] if pd.notna(row['Aircraft_Type']) else 'N/A'
        
        # Color code by distance
        if row['min_dist_NM'] < 0.5:
            row_style = ' style="background-color: #fff5f5;"'
            badge_class = 'badge-danger'
        elif row['min_dist_NM'] < 1.0:
            row_style = ' style="background-color: #fffbeb;"'
            badge_class = 'badge-warning'
        else:
            row_style = ''
            badge_class = 'badge-success'
        
        html += f'<tr{row_style}><td><strong>#{idx}</strong></td><td><strong>{callsign}</strong></td>'
        html += f'<td><span class="badge {badge_class}">{dist}</span></td><td>{sid}</td><td>{wake}</td><td>{ac_type}</td></tr>'
    
    html += '</tbody></table></div></div></div></body></html>'
    
    # Save
    output_path = 'Outputs/dashboard/top_50_noise_flights.html'
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(html)
    
    print(f"✓ Generated: {output_path}")


def generate_ias_statistics_html():
    """Generate interactive HTML for IAS statistics"""
    print("Generating IAS statistics HTML...")
    
    csv_path = 'Outputs/ias_analysis.csv'
    if not os.path.exists(csv_path):
        print(f"⚠ {csv_path} not found")
        return
        
    df = pd.read_csv(csv_path)
    
    # Calculate Stats
    total_flights = len(df)
    
    # Threshold Stats
    passed_thr = df['pasa_thr'].sum() if 'pasa_thr' in df.columns else 0
    missed_thr = total_flights - passed_thr
    
    avg_alt_thr = df['alt_thr'].mean() if 'alt_thr' in df.columns else 0
    std_alt_thr = df['alt_thr'].std() if 'alt_thr' in df.columns else 0
    
    # IAS Stats at Altitudes
    stats_data = []
    for alt in [850, 1500, 3500]:
        col = f'ias_{alt}'
        if col in df.columns:
            mean_val = df[col].mean()
            std_val = df[col].std()
            min_val = df[col].min()
            max_val = df[col].max()
            count = df[col].count()
            stats_data.append({
                'alt': alt,
                'mean': mean_val, 'std': std_val, 
                'min': min_val, 'max': max_val, 'count': count
            })
            
    # Start HTML
    html = create_html_header("IAS Statistics - LEBL", "#30cfd0", "#330867")
    html += '<div class="container"><div class="header">'
    html += '<img src="eetac-positiu-p3005.png" alt="EETAC Logo" class="logo">'
    html += '<h1>IAS Statistics</h1>'
    html += '<p>LEBL Departure Analysis - Speed & Threshold Performance</p></div><div class="content">'
    
    # 1. Threshold Crossing Stats
    html += '<div class="section"><h2>Threshold Crossing Performance</h2>'
    html += '<div class="metrics">'
    html += f'<div class="metric-card"><h3>Missed Threshold</h3><div class="value">{missed_thr}</div><div class="subvalue">Flights ({missed_thr/total_flights*100:.1f}%)</div></div>'
    html += f'<div class="metric-card"><h3>Avg Crossing Altitude</h3><div class="value">{avg_alt_thr:.1f} ft</div><div class="subvalue">Std Dev: {std_alt_thr:.1f} ft</div></div>'
    html += f'<div class="metric-card"><h3>Total Flights</h3><div class="value">{total_flights}</div><div class="subvalue">Analyzed</div></div>'
    html += '</div></div>'
    
    # 2. IAS Statistics Table
    html += '<div class="section"><h2>IAS at Altitudes (Knots)</h2><table><thead><tr>'
    html += '<th>Altitude</th><th>Count</th><th>Mean IAS</th><th>Std Dev</th><th>Min IAS</th><th>Max IAS</th>'
    html += '</tr></thead><tbody>'
    
    for row in stats_data:
        html += f'<tr><td><strong>{row["alt"]} ft</strong></td><td>{row["count"]}</td>'
        html += f'<td>{row["mean"]:.1f} kts</td><td>{row["std"]:.1f}</td>'
        html += f'<td>{row["min"]:.1f}</td><td>{row["max"]:.1f}</td></tr>'
        
    html += '</tbody></table></div>'
    
    # 3. Detailed Records (Optional, maybe limits to top outliers?)
    # For now, just the stats as requested.
    
    html += '</div></div></body></html>'
    
    # Save
    output_path = 'Outputs/dashboard/ias_statistics.html'
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(html)
    
    print(f"✓ Generated: {output_path}")


def main():
    """Generate all HTML reports"""
    print("\n" + "="*80)
    print("GENERATING HTML REPORTS")
    print("="*80)
    
    try:
        # Copy logo
        copy_logo()
        
        generate_summary_statistics_html()
        generate_runway_statistics_html()
        generate_violation_facts_html()
        generate_violations_summary_html()
        generate_top_noise_flights_html()
        generate_ias_statistics_html()
        
        print("\n" + "="*80)
        print("HTML REPORTS COMPLETE")
        print("="*80)
        print("\nGenerated files:")
        print("  - Outputs/dashboard/summary_statistics.html")
        print("  - Outputs/dashboard/runway_statistics.html")
        print("  - Outputs/dashboard/violation_facts.html")
        print("  - Outputs/dashboard/violations_summary.html")
        print("  - Outputs/dashboard/top_50_noise_flights.html")
        print("  - Outputs/dashboard/ias_statistics.html")
        
    except Exception as e:
        print(f"\n❌ Error generating reports: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
