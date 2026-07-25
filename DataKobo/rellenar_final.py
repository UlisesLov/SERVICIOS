import pandas as pd
import numpy as np

# El usuario conservó este archivo que YA TIENE los porcentajes perfectos
FILE_PATH = "/Users/ulises/Desktop/SERVICIOS/DataKobo/Diseño_Participativo_FINAL.xlsx"
OUTPUT_PATH = "/Users/ulises/Desktop/SERVICIOS/DataKobo/Completo.xlsx"

print(f"Cargando base final: {FILE_PATH}")
df = pd.read_excel(FILE_PATH, dtype=str)

# Rellenar todos los nulos (celdas vacías) con un texto genérico
# Esto asegura que ninguna celda en el Excel quede visualmente vacía ni se pierda en los filtros
df.fillna("Sin dato / No aplica", inplace=True)

# Exportar como Completo.xlsx
df.to_excel(OUTPUT_PATH, index=False)

print(f"¡Celdas vacías rellenadas! Guardado exitosamente como: {OUTPUT_PATH}")
