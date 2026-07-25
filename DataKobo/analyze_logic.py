import csv

CSV_PATH = "/Users/ulises/Desktop/SERVICIOS/DataKobo/Diseño_Participativo_para_Espacios_Públicos_-_all_versions_-_labels_-_2026-03-05-21-22-39.csv"

# Leer raw lines to avoid any column parsing errors
with open(CSV_PATH, 'r', encoding='utf-8') as f:
    reader = csv.reader(f, delimiter=';')
    headers = next(reader)
    rows = list(reader)

print(f"Loaded {len(rows)} rows.")

terms = ["no pude ir", "6 am", "8 pm", "6:00", "20:00"]
for term in terms:
    print(f"\n=== Searching for '{term}' in ALL columns ===")
    matches = []
    for r_idx, row in enumerate(rows):
        for c_idx, val in enumerate(row):
            if term.lower() in val.lower():
                matches.append((r_idx, c_idx, val))
    
    if not matches:
        print("  Not found.")
    else:
        for r_idx, c_idx, val in matches[:5]:
            hname = headers[c_idx] if c_idx < len(headers) else f"Col_{c_idx}"
            print(f"  Row {r_idx+2}: Col {c_idx} [{hname[:40]}] = '{val}'")
            
            # Show the neighboring column values
            print(f"    CONTEXT for row {r_idx+2}:")
            start_c = max(0, c_idx - 2)
            end_c = min(len(row), c_idx + 3)
            for i in range(start_c, end_c):
                hn = headers[i] if i < len(headers) else f"Col_{i}"
                print(f"      Col {i} [{hn[:30]}]: {row[i]}")
