#!/usr/bin/env python3
"""
=============================================================================
Script de Corrección: Base de datos KoboToolbox (VERSIÓN LIMPIA CONDENSADA)
=============================================================================

Este script consolida las respuestas de 6 versiones diferentes del formulario,
fusionando preguntas duplicadas conceptualmente para tener el CSV/Excel
lo más limpio posible.
=============================================================================
"""
import csv
import pandas as pd
import numpy as np
from datetime import datetime

# =============================================================================
# CONFIGURACIÓN
# =============================================================================
CSV_INPUT = "/Users/ulises/Desktop/SERVICIOS/DataKobo/Diseño_Participativo_para_Espacios_Públicos_-_all_versions_-_labels_-_2026-03-05-21-22-39.csv"
CSV_OUTPUT = "/Users/ulises/Desktop/SERVICIOS/DataKobo/Diseño_Participativo_SUPER_LIMPIO.csv"
EXCEL_OUTPUT = "/Users/ulises/Desktop/SERVICIOS/DataKobo/Diseño_Participativo_SUPER_LIMPIO.xlsx"

# =============================================================================
# COLUMNAS CANÓNICAS CONSOLIDADAS
# =============================================================================
# Redujimos el número combinando "Otros/Especifique" con su pregunta de texto principal,
# y mezclando de mejor forma las versiones alternativas.

CANONICAL_COLUMNS = [
    # Metadatos del envío
    "start",                     # 0
    "end",                       # 1
    
    # Demográficos
    "1. Edad",                   # 2
    "2. Sexo",                   # 3
    "3. Ocupación",              # 4
    "3. Ocupación (Especifique)",# 5
    
    # Contexto Proyecto
    "4. ¿Conoce el proyecto/predio/Unidad Deportiva?", # 6
    
    # Hábitos
    "5. ¿Practica algún deporte/actividad física?", # 7
    "6. Deportes que practica (Respuesta Abierta / Especificación)", # 8 -> Mezcla texto libre de V1 y especifique de V2
    "6. Deporte - Caminar/trotar",         # 9
    "6. Deporte - Gimnasio al aire libre", # 10
    "6. Deporte - Fútbol",                 # 11
    "6. Deporte - Básquetbol",             # 12
    "6. Deporte - Voleibol",               # 13
    "6. Deporte - Atletismo",              # 14
    "6. Deporte - Ciclismo",               # 15
    "6. Deporte - Aerobics/Zumba/Baile",   # 16
    "6. Deporte - Skateboarding",          # 17
    "6. Deporte - Yoga",                   # 18
    "6. Deporte - Tenis",                  # 19
    "6. Deporte - Otro",                   # 20
    
    "7. Frecuencia de práctica",           # 21
    "8. Horario conveniente",              # 22
    "9. ¿Con quién suele practicar?",      # 23
    
    "10. Medio principal de transporte (Original: texto)", # 24
    "10. Medio transporte (Especifique)",  # 25
    "10. Transporte - Caminando",          # 26
    "10. Transporte - Bicicleta",          # 27
    "10. Transporte - Transporte público", # 28
    "10. Transporte - Vehículo particular",# 29
    "10. Transporte - Moto/Taxi/Plataforma",# 30 (Combina moto y taxi)
    "10. Transporte - Otro",               # 31
    "9B. Tiempo de traslado dispuesto",    # 32
    
    # Razones de inactividad
    "10B. Razón inactividad (Abierta/Especifique)", # 33
    "10B. Razón - Falta de tiempo",        # 34
    "10B. Razón - Falta de espacios",      # 35
    "10B. Razón - Inseguridad/Costos",     # 36
    "10B. Razón - Falta motivación/Salud", # 37
    "10B. Razón - Cuidado personas/No hay act.", # 38
    "10B. Razón - Otro",                   # 39
    
    # Cultura y Espacios
    "11. Frecuencia actividades culturales", # 40
    "12. ¿Qué tan importante es una Unidad Deportiva? (1-5)",    # 41
    "12. ¿Qué tan satisfecho(a) está con espacios actuales? (1-5)", # 42
    
    "13. Problemas identificados en espacios deportivos (Abierta)", # 43
    "13. Problema - Falta mantenimiento/iluminación", # 44
    "13. Problema - Inseguridad/Canchas dañadas",    # 45
    "13. Problema - Falta sanitarios/agua/basura",  # 46
    "13. Problema - Accesibilidad/Falta actividades/Otro", # 47
    
    "14. Eventos culturales deseados (Abierta/Especifique)", # 48
    "14. Eventos - Festivales/locales",    # 49
    "14. Eventos - Obras de teatro",       # 50
    "14. Eventos - Conciertos",            # 51
    "14. Eventos - Exposiciones de arte",  # 52
    "14. Eventos - Exhibiciones de danza", # 53
    "14. Eventos - Torneos deportivos",    # 54
    "14. Eventos - Otro",                  # 55
    
    # La Unidad Deportiva ideal
    "15. Espacios a recuperar (Abierta)",  # 56
    "15. Espacios a recuperar (Canchas/Gradas/Alumbrado/Baños/Verdes)", # 57 (Consolidado de múltiples)
    
    "16. ¿Cómo se imagina/qué le gustaría ver en la Unidad? (Abierta)", # 58
    
    "17. Áreas a incluir (Abierta)",       # 59
    "17. Incluir - Canchas Deportivas",    # 60
    "17. Incluir - Áreas Infantiles/Recreativas", # 61
    "17. Incluir - Gimnasio/Calistenia/Pista correr", # 62
    "17. Incluir - Áreas verdes/Salón usos múltiples", # 63
    "17. Incluir - Servicios (Sanitarios/Vestidores/Bebederos)", # 64
    "17. Incluir - Infraestructura (Gradas/Estacionamiento)", # 65
    "17. Incluir - Otro",                  # 66
    
    # Entorno y Mejoras
    "18. Aspectos del entorno a fortalecer (Abierta/Especifique)", # 67
    "18. Entorno - Seguridad/Alumbrado",   # 68
    "18. Entorno - Limpieza/Mantenimiento",# 69
    "18. Entorno - Accesibilidad/Transporte", # 70
    "18. Entorno - Espacios convivencia/Otro", # 71
    
    "19. Mejoras prioritarias (Abierta/Especifique)", # 72
    "19. Mejoras - Iluminación/Seguridad", # 73
    "19. Mejoras - Sanitarios/Limpieza",   # 74
    "19. Mejoras - Canchas/Equipamiento/Accesibilidad", # 75
    "19. Mejoras - Área infantil/Actividades instructor", # 76
    "19. Mejoras - Otro",                  # 77
    
    # Datos personales
    "Nombre",                              # 78
    "Teléfono",                            # 79
    "Correo electrónico",                  # 80
    
    # Sistema
    "_submission_time",                    # 81
    "__version__"                          # 82
]

# =============================================================================
# MAPEO: orig_col -> (canonical_idx, custom_merge_function)
# custom_merge_function maneja combinar opciones de checkboxes si decidimos juntarlas
# =============================================================================
COL_MAP = {
    # start/end
    0: 0, 1: 1, 
    # Demos
    3: 2, 4: 3, 5: 4, 6: 5,
    # Proyecto
    7: 6, 57: 6, 58: 6, 59: 6,
    # Hábitos
    9: 7, 56: 7, 63: 7, 65: 7,
    
    # Deportes texto/Especifique
    10: 8, 23: 8, 67: 8,
    
    # Deportes checkboxes
    11: 9, 12: 10, 13: 11, 14: 12, 15: 13, 16: 14, 17: 15, 18: 16, 19: 17, 20: 18, 22: 19, 21: 20,
    
    # Frecuencia/horario
    24: 21, 60: 21, 68: 21, 69: 21,
    25: 22, 64: 22, 70: 22,
    26: 23,
    
    # Transporte
    27: 24, 28: 25,
    73: 26, 74: 27, 75: 28, 76: 29, 
    77: 30, 78: 30, # Moto + Taxi
    79: 31,
    
    71: 32, # Tiempo traslado
    
    # Razón inactividad
    80: 33, 90: 33,
    81: 34, 82: 35,
    83: 36, 84: 36, # Inseguridad + costos
    85: 37, 86: 37, # Motivación + salud
    87: 38, 88: 38, # Cuidado + No actividades
    89: 39,
    
    # Cultura/espacios
    29: 40, 91: 40, 92: 40,
    93: 41, 94: 42,
    
    # Problemas deportivos
    95: 43, 106: 43,
    96: 44, 97: 44,
    98: 45, 102: 45,
    99: 46, 100: 46, 103: 46,
    104: 47, 105: 47, 101: 47,
    
    # Eventos
    30: 48, 38: 48,
    31: 49, 32: 50, 33: 51, 34: 52, 35: 53, 37: 54, 36: 55,
    
    # Recuperar
    107: 56,
    108: 57, 109: 57, 110: 57, 111: 57, 112: 57, 113: 57,
    
    # Imaginación
    114: 58, 115: 58,
    
    # Áreas Incluir
    116: 59,
    117: 60, 118: 60, # Fut/Basquet
    119: 61, 125: 61, # Infantil/Comunitaria
    120: 62, 121: 62, 123: 62, # Pista/Gimnasio/Calistenia
    122: 63, 124: 63, # Verdes/Salón usos múltiples
    126: 64, 127: 64, 128: 64, # Baños/Vestidores/Bebederos
    129: 65, 130: 65, # Gradas/Estaionamiento
    131: 66,
    
    # Entorno
    39: 67, 47: 67,
    40: 68, 41: 68,
    42: 69,
    43: 70, 44: 70,
    45: 71, 46: 71,
    
    # Mejoras
    137: 72, 148: 72, 150: 72,
    138: 73, 139: 73,
    140: 74, 145: 74,
    141: 75, 143: 75, 144: 75,
    142: 76, 146: 76,
    147: 77,
    
    # Datos Personales
    49: 78, 133: 78,
    50: 79, 134: 79, 149: 79,
    51: 80, 135: 80, 160: 80,
    
    # Sistema
    165: 81, 170: 82
}

def clean_value(header, orig_val):
    val = orig_val.strip()
    if not val:
        return ""
        
    # Simplify checkbox '1' to the actual name of the choice
    # Original headers for checkboxes usually look like "Question,Choice"
    if val == "1" and "," in header:
        choice = header.split(",")[-1].strip()
        return choice
    # If the user answered "0" for a checkbox, interpret as empty
    if val == "0" and "," in header:
        return ""
        
    return val

def main():
    print("=" * 70)
    print("GENERANDO VERSIÓN SÚPER LIMPIA")
    print("=" * 70)
    
    with open(CSV_INPUT, 'r', encoding='utf-8') as f:
        reader = csv.reader(f, delimiter=';')
        orig_headers = next(reader)
        orig_rows = list(reader)
        
    output_rows = []
    
    for row in orig_rows:
        new_row = [""] * len(CANONICAL_COLUMNS)
        
        for orig_col_idx, raw_value in enumerate(row):
            if orig_col_idx not in COL_MAP:
                continue
                
            val = clean_value(orig_headers[orig_col_idx], raw_value)
            if not val:
                continue
                
            canonical_idx = COL_MAP[orig_col_idx]
            
            # If there's already data here, we append with comma if it's text/options
            if new_row[canonical_idx]:
                # Don't add if it's exactly the same value
                if val not in new_row[canonical_idx]:
                    new_row[canonical_idx] += f", {val}"
            else:
                new_row[canonical_idx] = val
                
        output_rows.append(new_row)
        
    # Escribir a Excel limpio con pandas
    df = pd.DataFrame(output_rows, columns=CANONICAL_COLUMNS)
    df.replace(r'^\s*$', np.nan, regex=True, inplace=True)
    df.replace('', np.nan, inplace=True)
    
    # Remove columns that are 100% NaN to keep excel super clean
    df.dropna(axis=1, how='all', inplace=True)
    
    df.to_excel(EXCEL_OUTPUT, index=False)
    
    print(f"Archivo súper limpio exportado a {EXCEL_OUTPUT}")
    print(f"Total registros: {len(df)}")
    print(f"Total columnas resultantes: {len(df.columns)} (de las {len(CANONICAL_COLUMNS)} iniciales consolidadas)")

if __name__ == "__main__":
    main()
