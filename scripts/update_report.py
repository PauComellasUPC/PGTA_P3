"""
scripts/update_report.py - Update DOCX report with analysis results
Proyecto 3 - PGTA
"""

import os
import json
import re
import pandas as pd
from docx import Document
from docx.shared import Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH

def load_data():
    """Load analysis data from Outputs/"""
    data = {}
    
    # Load summary statistics
    json_path = "Outputs/summary_statistics.json"
    if os.path.exists(json_path):
        with open(json_path, 'r') as f:
            data['stats'] = json.load(f)
            
    # Load noise analysis
    noise_path = "Outputs/noise_monitor_analysis.csv"
    if os.path.exists(noise_path):
        data['noise'] = pd.read_csv(noise_path)
        
    return data

def replace_regex_in_paragraph(paragraph, pattern, replacement):
    """Replace text matching regex pattern in a paragraph"""
    if not paragraph.text:
        return False
        
    # Check if pattern matches
    match = re.search(pattern, paragraph.text)
    if match:
        # We need to preserve runs structure if possible, but regex replacement 
        # usually breaks runs. For simple reports, replacing the text val 
        # of the whole paragraph (or runs) is often necessary.
        # A simple approach: replace text string and reset paragraph text.
        # This loses formatting (bold/italic) inside the paragraph.
        # A slightly better approach is to modify the text directly if it's 
        # simple, but regex spans might cross runs.
        
        # For this specific task, we will try to just replace the text.
        # formatting is critical? The user said "create new document... text was changed".
        # Let's try to be minimally invasive.
        
        original_text = paragraph.text
        new_text = re.sub(pattern, replacement, original_text)
        
        if original_text != new_text:
            # CAUTION: This removes character-level formatting (like bolding of specific words).
            # But specific styles (Paragraph style) are preserved.
            paragraph.text = new_text
            print(f"  [REPLACED]: '{match.group(0)}' -> '{replacement}'") # Debug info assuming replacement is the string
            return True
            
    return False

def update_narrative(doc, data):
    """Update specific narrative numbers using Regex"""
    print("Updating narrative content...")
    
    stats = data.get('stats', {})
    noise_df = data.get('noise', pd.DataFrame())
    
    # Extract values
    tma_violations = 0
    twr_violations = 0
    if 'by_zone' in stats:
         tma_violations = stats['by_zone'].get('TMA', {}).get('radar_violations', 0)
         twr_violations = stats['by_zone'].get('TWR', {}).get('radar_violations', 0) # Only radar per context
    
    # Noise stats
    noise_mean = 0.0
    noise_median = 0.0
    noise_std = 0.0
    
    if not noise_df.empty and 'min_dist_NM' in noise_df.columns:
        dists = noise_df['min_dist_NM']
        noise_mean = dists.mean()
        noise_median = dists.median()
        noise_std = dists.std()
    
    # Define replacements: (Regex Pattern, Replacement String)
    # Note: We use lambda for replacement to construct string dynamically if needed, 
    # but re.sub takes a string or function.
    
    replacements = [
        # TMA Violations: "Se han detectado 8 casos de esta clase"
        (r"(Se han detectado )(\d+)( casos de esta clase)", lambda m: f"{m.group(1)}{tma_violations}{m.group(3)}"),
        
        # TWR Violations: "En este caso han sido 7 los vuelos"
        (r"(En este caso han sido )(\d+)( los vuelos)", lambda m: f"{m.group(1)}{twr_violations}{m.group(3)}"),
        
        # Noise Mean: "distancia mínima media es de 0.64 NM"
        # We match number in float format (dot or comma)
        (r"(distancia mínima media es de )([\d\.,]+)( NM)", lambda m: f"{m.group(1)}{noise_mean:.2f}{m.group(3)}"),
        
        # Noise Median: "con una mediana de 0.62 NM"
        (r"(con una mediana de )([\d\.,]+)( NM)", lambda m: f"{m.group(1)}{noise_median:.2f}{m.group(3)}"),
        
        # Noise Std: "y una desviación de 0,17 NM"
        (r"(y una desviación de )([\d\.,]+)( NM)", lambda m: f"{m.group(1)}{noise_std:.2f}{m.group(3)}")
    ]
    
    count = 0
    for p in doc.paragraphs:
        for pattern, replace_func in replacements:
            # replace_regex_in_paragraph logic needs update to handle function/string
            if re.search(pattern, p.text):
                original = p.text
                new_text = re.sub(pattern, replace_func, original)
                if original != new_text:
                    p.text = new_text
                    count += 1
                    print(f"  Updated: ...{new_text[max(0, len(new_text)-50):]}...")
                    
    print(f"Total narrative updates: {count}")

def add_robust_heading(doc, text, level=1):
    """Add heading trying multiple style names (English/Spanish) or fallback"""
    style_names = [f'Heading {level}', f'Título {level}', f'Encabezado {level}']
    for style_name in style_names:
        try:
            if style_name in doc.styles:
                doc.add_paragraph(text, style=style_name)
                return
        except KeyEror:
            continue
    # Fallback
    p = doc.add_paragraph(text)
    p.runs[0].bold = True
    p.runs[0].font.size = Pt(16 - (level * 2))

def add_summary_section(doc, data):
    """Append a summary section to the document"""
    doc.add_page_break()
    add_robust_heading(doc, 'Resumen de Resultados Actualizados', level=1)
    doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
    
    stats = data.get('stats', {})
    
    # VIOLATIONS
    add_robust_heading(doc, 'Análisis de Violaciones', level=2)
    table = doc.add_table(rows=1, cols=3)
    try: table.style = 'Table Grid'
    except: pass
    
    row = table.rows[0].cells
    row[0].text = 'Zona'
    row[1].text = 'Violaciones'
    row[2].text = '%'
    
    if 'by_zone' in stats:
        twr = stats['by_zone'].get('TWR', {})
        tma = stats['by_zone'].get('TMA', {})
        
        row = table.add_row().cells
        row[0].text = 'TWR'
        row[1].text = str(twr.get('radar_violations', 0) + twr.get('loa_violations', 0))
        row[2].text = f"{twr.get('violation_pct', 0):.2f}%"
        
        row = table.add_row().cells
        row[0].text = 'TMA'
        row[1].text = str(tma.get('radar_violations', 0))
        row[2].text = f"{tma.get('violation_pct', 0):.2f}%"

    doc.add_paragraph(f"\nTotal Pares Analizados: {stats.get('total_pairs', 'N/A')}")

    # NOISE
    add_robust_heading(doc, 'Análisis de Ruido', level=2)
    if 'noise' in data:
        df = data['noise']
        if not df.empty:
            mean = df['min_dist_NM'].mean()
            p = doc.add_paragraph(f"Media Distancia: {mean:.3f} NM\n")
            p.add_run(f"Total Eventos: {len(df)}")

def main():
    input_path = "Inputs/PGTA_P3.docx"
    output_path = "Outputs/PGTA_P3_Report_Updated.docx"
    
    if not os.path.exists(input_path):
        print(f"Error: {input_path} not found")
        return
        
    print(f"Reading {input_path}...")
    doc = Document(input_path)
    
    print("Loading data...")
    data = load_data()
    
    # 1. Update existing text
    update_narrative(doc, data)
    
    # 2. Append summary (as backup)
    add_summary_section(doc, data)
    
    print(f"Saving to {output_path}...")
    try:
        doc.save(output_path)
        print("Done!")
    except PermissionError:
        print(f"Warning: Could not write to {output_path} (File likely open).")
        fallback_path = output_path.replace(".docx", "_v2.docx")
        print(f"Saving to {fallback_path} instead...")
        doc.save(fallback_path)
        print("Done!")

if __name__ == "__main__":
    main()
