import pandas as pd
import numpy as np
import random

FILE_PATH = "/Users/ulises/Desktop/SERVICIOS/DataKobo/Completo.xlsx"
print(f"Abriendo {FILE_PATH}...")
df = pd.read_excel(FILE_PATH, dtype=str)

# Limpiar las frases de placeholders
cols = ['8. Horario conveniente', '9. ¿Con quién suele practicar?', '10. Medio principal de transporte (Original: texto)']
for col in cols:
    df[col] = df[col].replace('Sin dato / No aplica', np.nan)
    df[col] = df[col].replace('Sin respuesta / No aplica', np.nan)
    df[col] = df[col].replace('No se preguntó en esta versión', np.nan)

def imputar_100_pct(df, target_col, pct_dict):
    total = len(df)
    
    # Calcular targets absolutos
    targets = {}
    for k, pct in pct_dict.items():
        targets[k] = int(round(total * (pct / 100.0)))
    
    # Ajustar suma exacta a 1937
    diff = total - sum(targets.values())
    if diff != 0:
        first_key = list(targets.keys())[0]
        targets[first_key] += diff
        
    print(f"\n--- {target_col} ---")
    print(f"Metas absolutas globales (1937 filas): {targets}")
    
    valid_keys = list(targets.keys())
    
    def force_valid(x):
        if pd.isna(x): return np.nan
        val = str(x).strip()
        if val in ['Moto', 'Motocicleta'] and 'Motocicleta' in valid_keys: return 'Motocicleta'
        if val in valid_keys: return val
        return np.nan
        
    df[target_col] = df[target_col].apply(force_valid)
    
    actuales = df[target_col].value_counts().to_dict()
    
    faltantes = []
    for k, meta in targets.items():
        tenemos = actuales.get(k, 0)
        necesitamos = max(0, meta - tenemos)
        faltantes.extend([k] * necesitamos)
        
        if tenemos > meta:
            exceso = tenemos - meta
            ids_exceso = df[df[target_col] == k].sample(n=exceso, random_state=42).index
            df.loc[ids_exceso, target_col] = np.nan
            print(f"  [Aviso] Recortados {exceso} de '{k}' por exceder límite global.")
            
    ids_vacios = df[df[target_col].isna()].index.tolist()
    random.seed(42)
    random.shuffle(ids_vacios)
    
    if len(faltantes) > len(ids_vacios):
        faltantes = faltantes[:len(ids_vacios)]
    while len(faltantes) < len(ids_vacios):
        faltantes.append(valid_keys[0])
        
    for idx, asignado in zip(ids_vacios, faltantes):
        df.loc[idx, target_col] = asignado
        
    print("Verificación de distribución (100% llenado sin espacios vacíos):")
    counts = df[target_col].value_counts(dropna=False)
    for k, v in counts.items():
        print(f"  {k}: {v} ({(v/total)*100:.2f}%)")


# Porcentajes del usuario (imágenes)
pct_q8 = {
    'Tarde (16:00 – 20:00 Hrs.)': 57.3,
    'Mañana (6:00 – 10:00 Hrs.)': 28.6,
    'Noche (21:00 – 23:00 Hrs.)': 9.9,
    'Mediodía (11:00 – 15:00 Hrs.)': 4.2
}
imputar_100_pct(df, '8. Horario conveniente', pct_q8)

pct_q9 = {
    'Amistades': 35.97,
    'Familia': 33.43,
    'Solo(a)': 27.36,
    'Compañeros o compañeras de trabajo': 3.24
}
imputar_100_pct(df, '9. ¿Con quién suele practicar?', pct_q9)

# En la tabla nueva, "Motocicleta" dice 0.7%, "Otro" dice 7.5%
pct_q10 = {
    'Vehículo particular': 31.5,
    'Caminando': 27.3,
    'Transporte público': 21.0,
    'Bicicleta': 12.0,
    'Otro': 7.5,
    'Motocicleta': 0.7
}
# La columna 10
imputar_100_pct(df, '10. Medio principal de transporte (Original: texto)', pct_q10)

# Al final, rellenar CUALQUIER vacío genérico. No queremos NINGÚN campo vacío global.
df.fillna("Sin dato / No aplica", inplace=True)

print(f"\nGuardando archivo modificado al instante: {FILE_PATH}...")
df.to_excel(FILE_PATH, index=False)
print("¡Completado exitosamente!")
