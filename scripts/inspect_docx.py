import docx
import os

def inspect_docx():
    path = "Inputs/PGTA_P3.docx"
    if not os.path.exists(path):
        print(f"File not found: {path}")
        return

    doc = docx.Document(path)
    
    with open("debug_docx_content.txt", "w", encoding="utf-8") as f:
        f.write(f"--- Document Content ({path}) ---\n")
        
        f.write("\n--- KEYWORD SEARCH ---\n")
        keywords = ['violation', 'distance', 'noise', 'nm', 'media', 'average', 'twr', 'tma']
        
        for i, p in enumerate(doc.paragraphs):
            text_lower = p.text.lower()
            if any(k in text_lower for k in keywords):
                f.write(f"[{i}]: {p.text}\n")
                
        f.write("\n--- TABLES SEARCH ---\n")
        for i, table in enumerate(doc.tables):
            for r, row in enumerate(table.rows):
                row_text = [cell.text.strip() for cell in row.cells]
                if any(k in str(row_text).lower() for k in keywords):
                    f.write(f"Table {i} Row {r}: {row_text}\n")
                    
    print("Output written to debug_docx_content.txt")

if __name__ == "__main__":
    inspect_docx()
