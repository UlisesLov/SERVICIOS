#!/usr/bin/env python3
"""
Script to analyze the KoboToolbox CSV and detect data corruption around Feb 15, 2026.
"""
import csv
import sys
from collections import defaultdict, Counter
from datetime import datetime

CSV_PATH = "/Users/ulises/Desktop/SERVICIOS/DataKobo/Diseño_Participativo_para_Espacios_Públicos_-_all_versions_-_labels_-_2026-03-05-21-22-39.csv"

# Read the CSV
with open(CSV_PATH, 'r', encoding='utf-8') as f:
    reader = csv.reader(f, delimiter=';')
    headers = next(reader)
    rows = list(reader)

print(f"=== RESUMEN GENERAL ===")
print(f"Total de columnas: {len(headers)}")
print(f"Total de filas de datos: {len(rows)}")
print()

# Print all column headers with index
print(f"=== COLUMNAS (HEADERS) ===")
for i, h in enumerate(headers):
    print(f"  Col {i}: {h[:100]}")
print()

# Find the __version__ column to track form versions
version_col = None
submission_time_col = None
start_col = 0
index_col = None

for i, h in enumerate(headers):
    if '__version__' in h:
        version_col = i
    if '_submission_time' in h:
        submission_time_col = i
    if '_index' in h:
        index_col = i

print(f"Version column index: {version_col}")
print(f"Submission time column index: {submission_time_col}")
print(f"Index column index: {index_col}")
print()

# Analyze submission dates and versions
date_version = defaultdict(list)
version_changes = []
prev_version = None

for row_idx, row in enumerate(rows):
    if submission_time_col and submission_time_col < len(row):
        sub_time = row[submission_time_col]
    else:
        sub_time = "N/A"
    
    if version_col and version_col < len(row):
        version = row[version_col]
    else:
        version = "N/A"
    
    # Extract the date
    date_str = sub_time[:10] if sub_time and len(sub_time) >= 10 else "N/A"
    date_version[date_str].append((row_idx + 2, version))  # +2 for 1-indexed + header
    
    if version != prev_version:
        version_changes.append((row_idx + 2, date_str, prev_version, version))
        prev_version = version

print(f"=== VERSIONES DEL FORMULARIO ===")
version_counts = Counter()
for date_str, entries in sorted(date_version.items()):
    for line_num, ver in entries:
        version_counts[ver] += 1

for ver, count in version_counts.most_common():
    print(f"  Version '{ver}': {count} registros")
print()

print(f"=== CAMBIOS DE VERSIÓN ===")
for line_num, date_str, old_ver, new_ver in version_changes:
    print(f"  Línea {line_num}, Fecha {date_str}: '{old_ver}' -> '{new_ver}'")
print()

print(f"=== REGISTROS POR FECHA ===")
for date_str, entries in sorted(date_version.items()):
    versions_on_date = set(ver for _, ver in entries)
    print(f"  {date_str}: {len(entries)} registros, versiones: {versions_on_date}")
print()

# Now identify which columns have data filled for each version
# Focus on the core question columns (first ~50 columns)
print(f"=== ANÁLISIS DE COLUMNAS CON DATOS POR VERSIÓN ===")

# Group rows by version
version_rows = defaultdict(list)
for row_idx, row in enumerate(rows):
    if version_col and version_col < len(row):
        version = row[version_col]
    else:
        version = "N/A"
    version_rows[version].append((row_idx, row))

for ver in sorted(version_rows.keys()):
    ver_data = version_rows[ver]
    print(f"\n  --- Versión: '{ver}' ({len(ver_data)} registros) ---")
    cols_with_data = {}
    for row_idx, row in ver_data:
        for col_idx, val in enumerate(row):
            if val and val.strip():
                if col_idx not in cols_with_data:
                    cols_with_data[col_idx] = 0
                cols_with_data[col_idx] += 1
    
    for col_idx in sorted(cols_with_data.keys()):
        header_name = headers[col_idx] if col_idx < len(headers) else f"COL_{col_idx}"
        count = cols_with_data[col_idx]
        # Only show columns that have significant data
        if count >= 1:
            short_header = header_name[:80]
            print(f"    Col {col_idx} ({short_header}): {count}/{len(ver_data)} registros con datos")

print()

# Specifically look at data around Feb 15
print(f"=== DATOS ALREDEDOR DEL 15 DE FEBRERO ===")
for row_idx, row in enumerate(rows):
    if submission_time_col and submission_time_col < len(row):
        sub_time = row[submission_time_col]
    else:
        continue
    
    if '2026-02-15' in sub_time or '2026-02-14' in sub_time or '2026-02-16' in sub_time:
        version = row[version_col] if version_col and version_col < len(row) else "N/A"
        start_time = row[0] if len(row) > 0 else ""
        
        # Check which "question" columns have data
        filled_cols = []
        for ci in range(len(row)):
            if row[ci] and row[ci].strip():
                filled_cols.append(ci)
        
        print(f"  Línea {row_idx+2}: start={start_time[:19]}, submitted={sub_time[:19]}, version={version}")
        print(f"    Columnas con datos: {filled_cols[:30]}...")
        
        # Show key question-answer pairs for first ~50 cols
        for ci in filled_cols:
            if ci < 50:
                hname = headers[ci][:60] if ci < len(headers) else f"COL_{ci}"
                print(f"      Col {ci} [{hname}] = '{row[ci][:60]}'")
        print()
