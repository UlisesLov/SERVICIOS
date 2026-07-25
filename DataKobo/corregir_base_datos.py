#!/usr/bin/env python3
"""
=============================================================================
Script de Corrección: Base de datos KoboToolbox
Diseño Participativo para Espacios Públicos - Atotonilco de Tula
=============================================================================

PROBLEMA DETECTADO:
El formulario en KoboToolbox fue editado al menos 6 veces (6 versiones).
Cada versión cambió los nombres/IDs internos de las preguntas, lo que causa
que al exportar "all_versions" con labels, KoboToolbox cree columnas 
separadas para cada versión de la misma pregunta.

Por ejemplo, la pregunta "¿Conoces el predio...?" en:
- Versión original (col 7): "4. ¿Conoces el predio dónde se ubicará..."
- Versión diferente (col 57): "4. ¿Conoces la Unidad Deportiva..."
- Versión diferente (col 58): "4. ¿Conoces la unidad deportiva..."

Esto NO es corrupción de datos per se, sino un problema de ESTRUCTURA 
causado por múltiples versiones del formulario en KoboToolbox.

SOLUCIÓN:
Este script unifica todas las versiones en un set estandarizado de columnas,
manteniendo las preguntas canónicas y mapeando las respuestas de cada versión
a las columnas correctas.
=============================================================================
"""
import csv
import sys
import os
from collections import defaultdict
from datetime import datetime
import pandas as pd
import numpy as np

# =============================================================================
# CONFIGURACIÓN
# =============================================================================
CSV_INPUT = "/Users/ulises/Desktop/SERVICIOS/DataKobo/Diseño_Participativo_para_Espacios_Públicos_-_all_versions_-_labels_-_2026-03-05-21-22-39.csv"
CSV_OUTPUT = "/Users/ulises/Desktop/SERVICIOS/DataKobo/Diseño_Participativo_CORREGIDO.csv"
EXCEL_OUTPUT = "/Users/ulises/Desktop/SERVICIOS/DataKobo/Diseño_Participativo_CORREGIDO.xlsx"
REPORT_OUTPUT = "/Users/ulises/Desktop/SERVICIOS/DataKobo/REPORTE_CORRECCIONES.txt"

# =============================================================================
# MAPEO DE PREGUNTAS CANÓNICAS
# =============================================================================
# Columnas canónicas (las que usará el CSV de salida)
# Formato: nombre_canonico -> lista de indices de columna donde puede aparecer la respuesta

CANONICAL_COLUMNS = [
    # --- Metadatos del formulario ---
    "start",                    # col 0
    "end",                      # col 1
    
    # --- Preguntas del cuestionario ---
    "1. ¿Cuál es tu edad?",     # col 3
    "2. ¿Cuál es tu sexo?",     # col 4
    "3. ¿Cuál es tu ocupación?",# col 5
    "3. Especifique ocupación",  # col 6
    
    "4. ¿Conoces el predio/unidad deportiva?",  # col 7, 57, 58, 59
    
    "Nota informativa (Sección 30)", # col 8, 61, 62, 66
    
    "5. ¿Practicas algún deporte o actividad física actualmente?", # col 9, 56, 63, 65
    
    "6. ¿Qué deportes o actividades físicas practicas? (texto)",   # col 10
    "6. Deportes - Caminar/trotar",         # col 11
    "6. Deportes - Gimnasio al aire libre", # col 12
    "6. Deportes - Fútbol",                 # col 13
    "6. Deportes - Básquetbol",             # col 14
    "6. Deportes - Voleibol",               # col 15
    "6. Deportes - Atletismo",              # col 16
    "6. Deportes - Ciclismo",               # col 17
    "6. Deportes - Aerobics/Zumba/Baile",   # col 18
    "6. Deportes - Skateboarding",          # col 19
    "6. Deportes - Yoga",                   # col 20
    "6. Deportes - Otro",                   # col 21
    "6. Deportes - Tenis",                  # col 22
    "6. Deportes - Especifique",            # col 23, 67
    
    "7. ¿Con qué frecuencia practicas estas actividades?", # col 24, 60, 68, 69
    "8. ¿Qué horario te resulta más conveniente?",         # col 25, 64, 70
    "9. ¿Con quién sueles practicar o asistir?",           # col 26
    
    "10. ¿Cuál es tu medio principal de transporte?",      # col 27
    "10. Especifique transporte",                           # col 28
    
    # Pregunta 10 alternativa (medio de transporte con checkboxes) - versiones nuevas
    "10alt. Transporte - Caminando",          # col 73
    "10alt. Transporte - Bicicleta",          # col 74
    "10alt. Transporte - Transporte público", # col 75
    "10alt. Transporte - Vehículo particular",# col 76
    "10alt. Transporte - Moto",               # col 77
    "10alt. Transporte - Taxi/Plataforma",    # col 78
    "10alt. Transporte - Otro",               # col 79
    
    # Pregunta 10 alternativa: razones de no practicar
    "10B. Si no realizas actividad física, razón principal (texto)", # col 80
    "10B. Razón - Falta de tiempo",           # col 81
    "10B. Razón - Falta de espacios cercanos",# col 82
    "10B. Razón - Inseguridad",               # col 83
    "10B. Razón - Costos",                    # col 84
    "10B. Razón - Falta de motivación",       # col 85
    "10B. Razón - Salud",                     # col 86
    "10B. Razón - Cuidado de personas",       # col 87
    "10B. Razón - No hay actividades para mi edad", # col 88
    "10B. Razón - Otro",                      # col 89
    "10B. Especifique razón",                 # col 90
    
    "9B. ¿Cuánto tiempo estás dispuesto(a) a trasladarte?", # col 71
    
    "11. ¿Con qué frecuencia participas en actividades culturales?", # col 29, 91, 92
    
    # Escala de satisfacción (versiones nuevas)
    "11B. ¿Qué tan importante es una Unidad Deportiva? (1-5)", # col 93
    "12B. ¿Qué tan satisfecho(a) estás con los espacios actuales? (1-5)", # col 94
    
    # Pregunta 13: Problemas en espacios deportivos (versiones nuevas)
    "13B. Principales problemas (texto)",     # col 95
    "13B. Problemas - Falta de mantenimiento",# col 96
    "13B. Problemas - Falta de iluminación",  # col 97
    "13B. Problemas - Inseguridad",           # col 98
    "13B. Problemas - Falta de sanitarios",   # col 99
    "13B. Problemas - Falta de agua",         # col 100
    "13B. Problemas - Equipamiento insuficiente", # col 101
    "13B. Problemas - Canchas dañadas",       # col 102
    "13B. Problemas - Basura",                # col 103
    "13B. Problemas - Falta de accesibilidad",# col 104
    "13B. Problemas - Falta de actividades",  # col 105
    "13B. Problemas - Otro",                  # col 106
    
    "12. ¿Qué tipo de eventos te gustaría ver? (texto)",   # col 30
    "12. Eventos - Festivales/eventos locales",  # col 31
    "12. Eventos - Obras de teatro",             # col 32
    "12. Eventos - Conciertos",                  # col 33
    "12. Eventos - Exposiciones de arte",        # col 34
    "12. Eventos - Exhibiciones de danza",       # col 35
    "12. Eventos - Otro",                        # col 36
    "12. Eventos - Torneos deportivos",          # col 37
    "12. Eventos - Especifique",                 # col 38
    
    # Pregunta 12alt: Espacios a recuperar (versiones nuevas)
    "12C. Espacios a recuperar (texto)",                     # col 107
    "12C. Espacios - Canchas deportivas",                    # col 108
    "12C. Espacios - Gradas",                                # col 109
    "12C. Espacios - Alumbrado",                             # col 110
    "12C. Espacios - Baños",                                 # col 111
    "12C. Espacios - Áreas verdes y jardineras",             # col 112
    "12C. Espacios - Otro",                                  # col 113
    
    "13. ¿Cómo te imaginas la unidad deportiva?",            # col 114
    "14. ¿Qué te gustaría ver en la unidad deportiva?",      # col 115
    
    # Pregunta 14: Espacios que debería incluir (versiones nuevas)
    "14B. Espacios/áreas a incluir (texto)",     # col 116
    "14B. Incluir - Cancha futbol",              # col 117
    "14B. Incluir - Cancha basquet",             # col 118
    "14B. Incluir - Área infantil",              # col 119
    "14B. Incluir - Pista para correr",          # col 120
    "14B. Incluir - Gimnasio al aire libre",     # col 121
    "14B. Incluir - Área verde",                 # col 122
    "14B. Incluir - Zona de calistenia",         # col 123
    "14B. Incluir - Salón de usos múltiples",    # col 124
    "14B. Incluir - Área recreativa comunitaria",# col 125
    "14B. Incluir - Sanitarios",                 # col 126
    "14B. Incluir - Vestidores",                 # col 127
    "14B. Incluir - Bebederos",                  # col 128
    "14B. Incluir - Gradas",                     # col 129
    "14B. Incluir - Estacionamiento",            # col 130
    "14B. Incluir - Otro",                       # col 131
    
    "13. Aspectos del entorno a fortalecer (texto)",               # col 39
    "13. Entorno - Seguridad",                                     # col 40
    "13. Entorno - Alumbrado público",                             # col 41
    "13. Entorno - Limpieza y mantenimiento",                      # col 42
    "13. Entorno - Accesibilidad y movilidad peatonal",            # col 43
    "13. Entorno - Transporte público y paradas cercanas",         # col 44
    "13. Entorno - Espacios de convivencia",                       # col 45
    "13. Entorno - Otro",                                          # col 46
    "13. Entorno - Especifique",                                   # col 47
    
    "14/16. ¿Te gustaría dejar tus datos de contacto?",  # col 48, 136
    
    "Nombre Completo",           # col 49, 133
    "Teléfono",                  # col 50, 134, 149
    "Correo electrónico",        # col 51, 135, 160
    
    # Pregunta 15 (versiones nuevas): mejoras prioritarias
    "15. Mejoras prioritarias (texto)",                   # col 137
    "15. Mejora - Iluminación",                           # col 138
    "15. Mejora - Seguridad",                             # col 139
    "15. Mejora - Sanitarios",                            # col 140
    "15. Mejora - Canchas",                               # col 141
    "15. Mejora - Área infantil",                         # col 142
    "15. Mejora - Equipamiento",                          # col 143
    "15. Mejora - Accesibilidad",                         # col 144
    "15. Mejora - Limpieza",                              # col 145
    "15. Mejora - Actividades con instructor(a)",         # col 146
    "15. Mejora - Otro",                                  # col 147
    "15. Mejora - Especifique",                           # col 148, 150
    
    # --- Metadatos del sistema ---
    "_id",                       # col 163
    "_uuid",                     # col 164
    "_submission_time",          # col 165
    "_validation_status",        # col 166
    "_notes",                    # col 167
    "_status",                   # col 168
    "_submitted_by",             # col 169
    "__version__",               # col 170
    "_tags",                     # col 171
    "meta/rootUuid",             # col 172
    "_index",                    # col 173
]

# Mapeo: índice_columna_original -> índice_en_CANONICAL_COLUMNS
# Este mapeo dice "el dato de la columna X del CSV original va a la columna canónica Y"
COL_MAP = {
    0: 0,     # start
    1: 1,     # end
    3: 2,     # 1. ¿Cuál es tu edad?
    4: 3,     # 2. ¿Cuál es tu sexo?
    5: 4,     # 3. ¿Cuál es tu ocupación?
    6: 5,     # Especifique ocupación
    
    # Pregunta 4 (varias versiones del texto)
    7: 6,     # 4. ¿Conoces el predio...?
    57: 6,    # 4. ¿Conoces la Unidad Deportiva...?
    58: 6,    # 4. ¿Conoces la unidad deportiva...?
    59: 6,    # 4. ¿Visitarías la unidad deportiva...?
    
    # Nota informativa
    8: 7,     # Nota original
    61: 7,    # Nota versión 2
    62: 7,    # Nota versión 3
    66: 7,    # Nota versión 4
    
    # Pregunta 5
    9: 8,     # 5. ¿Practicas...? (original)
    56: 8,    # 3. ¿Actualmente realizas...?
    63: 8,    # 5. ¿Practicas...? (versión alterna con espacio)
    65: 8,    # 5. ¿Practicas...? (otra versión)
    
    # Pregunta 6 (deportes)
    10: 9,    # 6. Deportes (texto)
    11: 10,   # Caminar/trotar
    12: 11,   # Gimnasio al aire libre
    13: 12,   # Fútbol
    14: 13,   # Básquetbol
    15: 14,   # Voleibol
    16: 15,   # Atletismo
    17: 16,   # Ciclismo
    18: 17,   # Aerobics/Zumba/Baile
    19: 18,   # Skateboarding
    20: 19,   # Yoga
    21: 20,   # Otro
    22: 21,   # Tenis
    23: 22,   # Especifique deporte
    67: 22,   # especifique (versión alterna)
    
    # Pregunta 7 frecuencia
    24: 23,   # 7. ¿Con qué frecuencia...? (original)
    60: 23,   # 5. ¿Con qué frecuencia...? (versión alterna)
    68: 23,   # 6. ¿Con qué frecuencia...? (otra versión)
    69: 23,   # 7. ¿Con qué frecuencia? (otra versión)
    
    # Pregunta 8 horario
    25: 24,   # 8. ¿Qué horario...? (original)
    64: 24,   # 6. ¿En qué horario...?
    70: 24,   # 7. ¿Qué horario...?
    
    # Pregunta 9/26
    26: 25,   # 9. ¿Con quién sueles...?
    
    # Pregunta 10 transporte
    27: 26,   # 10. Transporte principal
    28: 27,   # Especifique transporte
    
    # Transporte checkboxes (versión alternativa)
    73: 28,   # Caminando
    74: 29,   # Bicicleta
    75: 30,   # Transporte público
    76: 31,   # Vehículo particular
    77: 32,   # Moto
    78: 33,   # Taxi/Plataforma
    79: 34,   # Otro
    
    # Razones de no practicar
    80: 35,   # Razón texto
    81: 36,   # Falta de tiempo
    82: 37,   # Falta de espacios
    83: 38,   # Inseguridad
    84: 39,   # Costos
    85: 40,   # Falta de motivación
    86: 41,   # Salud
    87: 42,   # Cuidado de personas
    88: 43,   # No hay actividades
    89: 44,   # Otro razón
    90: 45,   # Especifique razón
    
    71: 46,   # Tiempo de traslado
    
    # Pregunta 11 frecuencia cultural
    29: 47,   # 11. Frecuencia actividades culturales (original)
    91: 47,   # 10. Misma pregunta versión alterna
    92: 47,   # 11. versión alterna
    
    # Escalas
    93: 48,   # Importancia 1-5
    94: 49,   # Satisfacción 1-5
    
    # Problemas espacios deportivos
    95: 50,   # Problemas texto
    96: 51,   # Falta mantenimiento
    97: 52,   # Falta iluminación
    98: 53,   # Inseguridad
    99: 54,   # Falta sanitarios
    100: 55,  # Falta agua
    101: 56,  # Equipamiento insuficiente
    102: 57,  # Canchas dañadas
    103: 58,  # Basura
    104: 59,  # Falta accesibilidad
    105: 60,  # Falta de actividades
    106: 61,  # Otro problema
    
    # Pregunta 12 eventos
    30: 62,   # 12. Eventos texto
    31: 63,   # Festivales
    32: 64,   # Obras de teatro
    33: 65,   # Conciertos
    34: 66,   # Exposiciones de arte
    35: 67,   # Exhibiciones de danza
    36: 68,   # Otro evento
    37: 69,   # Torneos deportivos
    38: 70,   # Especifique evento
    
    # Espacios a recuperar
    107: 71,  # Texto
    108: 72,  # Canchas
    109: 73,  # Gradas
    110: 74,  # Alumbrado
    111: 75,  # Baños
    112: 76,  # Áreas verdes
    113: 77,  # Otro espacio
    
    114: 78,  # Cómo te imaginas
    115: 79,  # Qué te gustaría ver
    
    # Espacios a incluir
    116: 80,  # Texto
    117: 81,  # Cancha futbol
    118: 82,  # Cancha basquet
    119: 83,  # Área infantil
    120: 84,  # Pista correr
    121: 85,  # Gimnasio
    122: 86,  # Área verde
    123: 87,  # Zona calistenia
    124: 88,  # Salón usos múltiples
    125: 89,  # Área recreativa
    126: 90,  # Sanitarios
    127: 91,  # Vestidores
    128: 92,  # Bebederos
    129: 93,  # Gradas
    130: 94,  # Estacionamiento
    131: 95,  # Otro incluir
    
    # Aspectos del entorno
    39: 96,   # Entorno texto
    40: 97,   # Seguridad
    41: 98,   # Alumbrado
    42: 99,   # Limpieza
    43: 100,  # Accesibilidad
    44: 101,  # Transporte público
    45: 102,  # Espacios convivencia
    46: 103,  # Otro entorno
    47: 104,  # Especifique entorno
    
    # Datos contacto
    48: 105,  # ¿Datos contacto?
    136: 105, # versión alterna
    
    49: 106,  # Nombre
    133: 106, # versión alterna
    
    50: 107,  # Teléfono
    134: 107, # versión alterna
    149: 107, # versión alterna
    
    51: 108,  # Correo
    135: 108, # versión alterna
    160: 108, # versión alterna
    
    # Mejoras prioritarias
    137: 109, # Texto
    138: 110, # Iluminación
    139: 111, # Seguridad
    140: 112, # Sanitarios
    141: 113, # Canchas
    142: 114, # Área infantil
    143: 115, # Equipamiento
    144: 116, # Accesibilidad
    145: 117, # Limpieza
    146: 118, # Actividades con instructor
    147: 119, # Otro mejora
    148: 120, # Especifique mejora
    150: 120, # versión alterna
    
    # Metadatos del sistema
    163: 121, # _id
    164: 122, # _uuid
    165: 123, # _submission_time
    166: 124, # _validation_status
    167: 125, # _notes
    168: 126, # _status
    169: 127, # _submitted_by
    170: 128, # __version__
    171: 129, # _tags
    172: 130, # meta/rootUuid
    173: 131, # _index
}

# =============================================================================
# PROCESAMIENTO
# =============================================================================
def main():
    print("=" * 70)
    print("CORRECCIÓN DE BASE DE DATOS - Diseño Participativo")
    print("Atotonilco de Tula")
    print("=" * 70)
    print()
    
    # Leer el CSV original
    with open(CSV_INPUT, 'r', encoding='utf-8') as f:
        reader = csv.reader(f, delimiter=';')
        original_headers = next(reader)
        original_rows = list(reader)
    
    print(f"Archivo original: {len(original_rows)} registros, {len(original_headers)} columnas")
    
    # Preparar registros de correcciones
    corrections_log = []
    corrections_log.append("=" * 70)
    corrections_log.append("REPORTE DE CORRECCIONES")
    corrections_log.append(f"Fecha: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    corrections_log.append("=" * 70)
    corrections_log.append("")
    
    # Estadísticas
    stats = {
        'total_rows': len(original_rows),
        'rows_with_corrections': 0,
        'total_field_moves': 0,
        'per_version': defaultdict(int),
        'affected_questions': defaultdict(int),
    }
    
    # Procesar cada fila
    output_rows = []
    
    for row_idx, row in enumerate(original_rows):
        # Determinar la versión
        version = row[170] if len(row) > 170 else ""
        stats['per_version'][version] += 1
        
        # Crear nueva fila con columnas canónicas
        new_row = [""] * len(CANONICAL_COLUMNS)
        had_correction = False
        
        for orig_col_idx, value in enumerate(row):
            if not value or not value.strip():
                continue
            
            if orig_col_idx in COL_MAP:
                canonical_idx = COL_MAP[orig_col_idx]
                
                # Si ya hay un valor en la posición canónica, preferir el no-vacío
                if new_row[canonical_idx] and new_row[canonical_idx].strip():
                    # Hay conflicto, mantener el existente (primer valor encontrado)
                    continue
                
                new_row[canonical_idx] = value.strip()
                
                # ¿Es una "corrección"? (dato movido de una columna alternativa)
                # Las columnas canónicas principales son las del grupo original
                # Si el dato viene de una columna alternativa (>52 y <163), es una corrección
                if orig_col_idx > 52 and orig_col_idx < 163:
                    had_correction = True
                    stats['total_field_moves'] += 1
                    canonical_name = CANONICAL_COLUMNS[canonical_idx] if canonical_idx < len(CANONICAL_COLUMNS) else f"Col_{canonical_idx}"
                    original_header = original_headers[orig_col_idx] if orig_col_idx < len(original_headers) else f"Col_{orig_col_idx}"
                    stats['affected_questions'][canonical_name] += 1
                    
            # Notar columnas que no están mapeadas (ignorar notas/agradecimiento y cols vacías)
            # Columnas 52-66 son notas de bienvenida y agradecimiento (no datos)
            # Columnas 151-162 son notas de "Gracias por tu tiempo" (no datos)
        
        if had_correction:
            stats['rows_with_corrections'] += 1
            corrections_log.append(f"Fila {row_idx+2} (índice {row_idx+1}): Versión={version}, se movieron campos")
        
        output_rows.append(new_row)
    
    # Escribir CSV corregido
    with open(CSV_OUTPUT, 'w', encoding='utf-8', newline='') as f:
        writer = csv.writer(f, delimiter=';', quoting=csv.QUOTE_MINIMAL)
        writer.writerow(CANONICAL_COLUMNS)
        writer.writerows(output_rows)
    
    print(f"\nGenerando archivo Excel limpio (esto puede tomar unos segundos)...")
    # Crear DataFrame de pandas
    df = pd.DataFrame(output_rows, columns=CANONICAL_COLUMNS)
    
    # Limpiar: Reemplazar estrings vacíos o de puros espacios por NaN (celdas completamente vacías en el Excel)
    df.replace(r'^\s*$', np.nan, regex=True, inplace=True)
    
    # También asegurar que campos que quedaron vacíos en el armado sean NaN
    df.replace('', np.nan, inplace=True)
    
    # Eliminar columnas que estén completamente vacías (opcional, dejamos todas para consistencia, pero sin datos)
    df.to_excel(EXCEL_OUTPUT, index=False)
    
    print(f"CSV corregido guardado en: {CSV_OUTPUT}")
    print(f"Excel (XLSX) limpio guardado en: {EXCEL_OUTPUT}")
    print(f"  - {len(output_rows)} registros")
    
    # Generar resumen de estadísticas
    corrections_log.append("")
    corrections_log.append("=" * 70)
    corrections_log.append("RESUMEN DE ESTADÍSTICAS")
    corrections_log.append("=" * 70)
    corrections_log.append(f"Total de registros procesados: {stats['total_rows']}")
    corrections_log.append(f"Registros con correcciones: {stats['rows_with_corrections']}")
    corrections_log.append(f"Total de campos movidos: {stats['total_field_moves']}")
    corrections_log.append("")
    corrections_log.append("Registros por versión del formulario:")
    for ver, count in sorted(stats['per_version'].items(), key=lambda x: -x[1]):
        corrections_log.append(f"  {ver}: {count} registros")
    corrections_log.append("")
    corrections_log.append("Preguntas más afectadas por correcciones:")
    for question, count in sorted(stats['affected_questions'].items(), key=lambda x: -x[1]):
        corrections_log.append(f"  {question}: {count} campos movidos")
    
    # Escribir reporte
    with open(REPORT_OUTPUT, 'w', encoding='utf-8') as f:
        f.write("\n".join(corrections_log))
    
    print(f"\nReporte de correcciones guardado en: {REPORT_OUTPUT}")
    
    # Imprimir resumen
    print("\n" + "=" * 70)
    print("RESUMEN")
    print("=" * 70)
    print(f"Total de registros: {stats['total_rows']}")
    print(f"Registros con correcciones: {stats['rows_with_corrections']}")
    print(f"Total de campos reubicados: {stats['total_field_moves']}")
    print(f"\nVersiones encontradas:")
    for ver, count in sorted(stats['per_version'].items(), key=lambda x: -x[1]):
        print(f"  {ver}: {count} registros")
    print(f"\nPreguntas más afectadas:")
    for question, count in sorted(stats['affected_questions'].items(), key=lambda x: -x[1])[:10]:
        print(f"  {question}: {count} movimientos")

if __name__ == "__main__":
    main()
