import pandas as pd
import os

base_name = "Hidalgo – Catálogo Nacional de Pueblos y Comunidades Indígenas y Afromexicanas"
extension = ".csv"
dir_path = "data_inpi"

all_dataframes = []

# Primero el archivo sin número
file_path_1 = os.path.join(dir_path, f"{base_name}{extension}")
if os.path.exists(file_path_1):
    print(f"Leyendo {file_path_1}...")
    df_1 = pd.read_csv(file_path_1)
    all_dataframes.append(df_1)
else:
    print(f"Advertencia: No se encontró {file_path_1}")

# Luego los archivos 2 a 44
for i in range(2, 45):
    file_path = os.path.join(dir_path, f"{base_name}-{i}{extension}")
    if os.path.exists(file_path):
        print(f"Leyendo {file_path}...")
        df = pd.read_csv(file_path)
        all_dataframes.append(df)
    else:
        print(f"Advertencia: No se encontró {file_path}")

# Concatenar todos
merged_df = pd.concat(all_dataframes, ignore_index=True)

# Guardar el resultado
output_path = os.path.join(dir_path, "inpi_unificado_completo.csv")
merged_df.to_csv(output_path, index=False)
print(f"Fusionados {len(all_dataframes)} archivos.")
print(f"Archivo guardado exitosamente en: {output_path}")
print(f"Total de filas: {len(merged_df)}")
