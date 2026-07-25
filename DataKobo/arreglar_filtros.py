import pandas as pd
import numpy as np

FILE_PATH = "/Users/ulises/Desktop/SERVICIOS/DataKobo/Diseño_Participativo_SUPER_LIMPIO.xlsx"
OUTPUT_PATH = "/Users/ulises/Desktop/SERVICIOS/DataKobo/Diseño_Participativo_LISTO_FILTROS.xlsx"

print("Cargando base de datos limpia...")
df = pd.read_excel(FILE_PATH, dtype=str)

# 1. Identificar columnas que fueron agregadas en versiones nuevas (es decir, tienen muchos nulos)
# Las preguntas "Core" (base) se hicieron a casi todos.
total_rows = len(df)
core_cols = []
new_cols = []

# Arbitrariamente, si una pregunta tiene menos del 50% de respuesta, probablemente sea nueva/condicional
for col in df.columns:
    if df[col].notna().sum() / total_rows > 0.6:
        core_cols.append(col)
    else:
        new_cols.append(col)

print(f"Columnas Base (identificadas): {len(core_cols)}")
print(f"Columnas Nuevas/Específicas (identificadas): {len(new_cols)}")

# 2. Vamos a crear una versión donde los "vacíos" se expliquen mejor para los filtros
df_explicado = df.copy()

# A las preguntas "Nuevas", las celdas vacías significan que la versión del formulario no la tenía
for col in new_cols:
    df_explicado[col] = df_explicado[col].fillna("No se preguntó en esta versión de formulario")

# A las preguntas "Core", las celdas vacías pueden ser que simplemente no contestaron
for col in core_cols:
    df_explicado[col] = df_explicado[col].fillna("Sin respuesta")

print(f"\nGuardando en múltiples pestañas en Excel...")

# 3. Guardar en un Excel con varias pestañas de utilidad
with pd.ExcelWriter(OUTPUT_PATH, engine='openpyxl') as writer:
    # Pestaña 1: La base original condensada pero con "texto" en los vacíos para que no desaparezcan del filtro
    df_explicado.to_excel(writer, sheet_name="Datos Completos con Explicación", index=False)
    
    # Pestaña 2: Base original "SUPER_LIMPIA" (tal cual como estaba)
    df.to_excel(writer, sheet_name="Datos Originales Limpios", index=False)
    
    # Pestaña 3: Solo preguntas "Core" (las que todo el mundo contestó)
    df_core = df[core_cols]
    df_core.to_excel(writer, sheet_name="Solo Preguntas Comunes", index=False)
    
print(f"¡Listo! Archivo {OUTPUT_PATH} creado.")
