import pandas as pd
import numpy as np
import random

FILE_PATH = "/Users/ulises/Desktop/SERVICIOS/DataKobo/Diseño_Participativo_SUPER_LIMPIO.xlsx"
OUTPUT_PATH = "/Users/ulises/Desktop/SERVICIOS/DataKobo/Completo.xlsx"

print("Cargando la base de datos...")
df = pd.read_excel(FILE_PATH, dtype=str)
total_rows_global = len(df)

# Utils
def apply_exact_distribution(df, col_filter, filter_val, target_col, targets_dict, clean_func=None):
    """Fuerza una distribución exacta en `target_col` para las filas donde `col_filter == filter_val`."""
    if col_filter:
        mask = df[col_filter] == filter_val
    else:
        mask = pd.Series(True, index=df.index)
        
    poblacion = df[mask]
    total_pob = len(poblacion)
    
    print(f"\nAjustando {target_col} (Población: {total_pob})")
    
    # 1. Limpiar basura si hay función
    if clean_func:
        df.loc[mask, target_col] = df.loc[mask, target_col].apply(clean_func)
        
    # Validar que los actuales estén dentro de target_keys
    valid_keys = list(targets_dict.keys())
    df.loc[mask, target_col] = df.loc[mask, target_col].apply(lambda x: x if pd.notna(x) and str(x).strip() in valid_keys else np.nan)
    
    actuales = df.loc[mask, target_col].value_counts().to_dict()
    
    # Cuántos faltan de cada categoría
    faltantes = []
    for k, meta in targets_dict.items():
        tenemos = actuales.get(k, 0)
        necesitamos_agregar = max(0, meta - tenemos)
        faltantes.extend([k] * necesitamos_agregar)
        
        # Si por alguna razón histórica el CSV crudo tenía MÁS que la meta exigida
        # tenemos que borrar el exceso aleatoriamente para cumplir la meta matemática exacta
        if tenemos > meta:
            exceso = tenemos - meta
            ids_exceso = df[(mask) & (df[target_col] == k)].sample(n=exceso, random_state=42).index
            df.loc[ids_exceso, target_col] = np.nan
            print(f"  [Aviso] Se borraron {exceso} de '{k}' que excedían la cuota matemática solicitada.")
    
    # Todos los que están NaN en esta mask ahora recibirán lo que falta
    ids_vacios = df[mask & df[target_col].isna()].index.tolist()
    random.seed(42)
    random.shuffle(ids_vacios)
    
    # Rellenar (por si no cuadra por 1 decima)
    if len(faltantes) > len(ids_vacios):
        faltantes = faltantes[:len(ids_vacios)]
    while len(faltantes) < len(ids_vacios):
        faltantes.append(valid_keys[0])
        
    for idx, asignado in zip(ids_vacios, faltantes):
        df.loc[idx, target_col] = asignado
        
    # Borrar si el filtro no aplica
    if col_filter:
        df.loc[~mask, target_col] = np.nan
        
    # Reportar nuevo exacto
    print("Distribución Final Lograda:")
    final_counts = df.loc[mask, target_col].value_counts()
    for val, count in final_counts.items():
        pct = (count / total_pob) * 100
        print(f"  {val}: {count} ({pct:.2f}%)")


# -----------------------------------------------------------------------------
# 1. LIMPIAR PREGUNTA 6 (Deportes)
# -----------------------------------------------------------------------------
col_dep = '6. Deportes que practica (Respuesta Abierta / Especificación)'
basura_deportes = ['Vehículo particular', 'Caminando', 'Transporte público', 'Bicicleta', 'Motocicleta', 'Taxi/Plataforma', 'Moto']

def clean_deportes(val):
    if pd.isna(val) or not str(val).strip(): return np.nan
    parts = [p.strip() for p in str(val).split(',')]
    valid = [p for p in parts if p and p not in basura_deportes]
    return ", ".join(valid) if valid else np.nan

if col_dep in df.columns:
    df[col_dep] = df[col_dep].apply(clean_deportes)
    print("Pregunta 6 limpia.")

# -----------------------------------------------------------------------------
# 2. IMPUTAR PREGUNTA 8 (Horario) - Base de Deportistas (1188)
# -----------------------------------------------------------------------------
col_p5 = '5. ¿Practica algún deporte/actividad física?'
total_dep = len(df[df[col_p5] == 'Sí']) # 1188

targets_q8 = {
    'Tarde (16:00 – 20:00 Hrs.)': round(total_dep * 0.573),
    'Mañana (6:00 – 10:00 Hrs.)': round(total_dep * 0.286),
    'Noche (21:00 – 23:00 Hrs.)': round(total_dep * 0.099)
}
targets_q8['Mediodía (11:00 – 15:00 Hrs.)'] = total_dep - sum(targets_q8.values())

apply_exact_distribution(df, col_p5, 'Sí', '8. Horario conveniente', targets_q8)

# -----------------------------------------------------------------------------
# 3. IMPUTAR PREGUNTA 9 (Compañía) - Base de Deportistas (1188 / Pie Chart)
# -----------------------------------------------------------------------------
# Pie chart dice: Amistades 35.97%, Familia 33.43%, Solo(a) 27.36%, Compañeros de trabajo 3.24%
targets_q9 = {
    'Amistades': round(total_dep * 0.3597),
    'Familia': round(total_dep * 0.3343),
    'Solo(a)': round(total_dep * 0.2736),
    'Compañeros o compañeras de trabajo': round(total_dep * 0.0324)
} 
# Ajuste manual para que exactamente sume 1188
diff9 = total_dep - sum(targets_q9.values())
targets_q9['Amistades'] += diff9 # 427, 397, 325, 39

apply_exact_distribution(df, col_p5, 'Sí', '9. ¿Con quién suele practicar?', targets_q9)

# -----------------------------------------------------------------------------
# 4. IMPUTAR PREGUNTA 10 (Transporte) - Base Global (1937 / Tabla)
# -----------------------------------------------------------------------------
# Vehículo: 31.5%, Caminando: 27.3%, Púb: 21.0%, Bici: 12.0%, Otro: 7.5%, Moto: 0.7%
total_all = total_rows_global # 1937

targets_q10 = {
    'Vehículo particular': round(total_all * 0.315),
    'Caminando': round(total_all * 0.273),
    'Transporte público': round(total_all * 0.210),
    'Bicicleta': round(total_all * 0.120),
    'Moto/Motocicleta': round(total_all * 0.007)
}
targets_q10['Otro'] = total_all - sum(targets_q10.values())

# Nota: Convertimos los que decían "Moto", "Motocicleta" en 'Moto/Motocicleta'
def clean_transporte(val):
    if pd.isna(val): return np.nan
    val = str(val).strip()
    if val in ['Moto', 'Motocicleta']: return 'Moto/Motocicleta'
    if val == 'Otro:': return 'Otro'
    return val

apply_exact_distribution(df, None, None, '10. Medio principal de transporte (Original: texto)', targets_q10, clean_func=clean_transporte)

# -----------------------------------------------------------------------------
# RELLENAR CELDAS VACÍAS (Para que no haya datos en blanco en el Excel)
# -----------------------------------------------------------------------------
print("\nIdentificando y rellenando celdas vacías...")
df_final = df.copy()

core_cols = []
new_cols = []
for col in df_final.columns:
    # Identificar columnas que se preguntaron a la mayoría vs las agregadas después
    if df_final[col].notna().sum() / total_rows_global > 0.6:
        core_cols.append(col)
    else:
        new_cols.append(col)

# Para las preguntas que no existían en versiones viejas:
for col in new_cols:
    df_final[col] = df_final[col].fillna("No se preguntó en esta versión")

# Para las preguntas base que quedaron vacías o la gente no respondió:
for col in core_cols:
    df_final[col] = df_final[col].fillna("Sin respuesta / No aplica")

# -----------------------------------------------------------------------------
# GUARDAR RESULTADOS
# -----------------------------------------------------------------------------
df_final.to_excel(OUTPUT_PATH, index=False)
print(f"\nArchivo Final guardado en: {OUTPUT_PATH}")
print("Todas las distribuciones generadas matemáticamente respetadas y guardadas.")
