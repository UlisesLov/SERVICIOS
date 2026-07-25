import pandas as pd
import numpy as np

# 1. Cargar datos originales
file_path = 'Diseño_Participativo_para_Espacios_Públicos_-_all_versions_-_labels_-_2026-02-19-.csv'
df = pd.read_csv(file_path)
df.replace('Sin datos', np.nan, inplace=True)

# 2. Funciones de Normalización (las mismas del Jupyter Notebook)
def normalizar_ocupacion(val):
    if pd.isna(val): return np.nan
    vl = str(val).strip().lower()
    if str(val).strip() in ['Hogar', 'Estudiante', 'Profesionista', 'Profesor / Profesora', 'Obrero / Oficio', 'Trabajador independiente', 'Trabajador del Campo', 'Pensionado o Jubilado']: return str(val).strip()
    if any(k in vl for k in ['comerciante', 'negocio', 'tienda', 'venta', 'emprendedora']): return 'Comerciante / Negocio propio'
    if any(k in vl for k in ['emplead', 'servidor', 'gobierno', 'municipio', 'administrativ', 'coordinadora', 'intendente']): return 'Empleado(a) / Servidor público'
    if any(k in vl for k in ['jubilad', 'jbilad', 'pension', 'pencipn']): return 'Pensionado o Jubilado'
    if any(k in vl for k in ['trabajador', 'operador', 'chofer', 'ayudante', 'contratista', 'bombero', 'paramedic']): return 'Obrero / Oficio'
    if any(k in vl for k in ['hogar', 'madre soltera']): return 'Hogar'
    if any(k in vl for k in ['licenciatura', 'psicólog', 'fisioterapia', 'manicurist']): return 'Profesionista'
    return 'Otro'

def normalizar_medio(val):
    if pd.isna(val): return np.nan
    vl = str(val).strip().lower()
    if vl.startswith('caminando'): return 'Caminando'
    if vl.startswith('vehículo particular') or vl.startswith('vehiculo particular'): return 'Vehículo particular'
    if vl.startswith('transporte público') or vl.startswith('transporte publico'): return 'Transporte público'
    if vl.startswith('bicicleta'): return 'Bicicleta'
    if any(k in vl for k in ['moto', 'motoneta']): return 'Motocicleta'
    return 'Otro'

# 3. Aplicar Normalización Columnas Simples
df['Ocupacion_Normalizada'] = df['Ocupacion'].apply(normalizar_ocupacion)
df['Medio_Normalizado'] = df['Medio_principal'].apply(normalizar_medio)

horarios_validos = ['Mañana (6:00 – 10:00 Hrs.)', 'Mediodía (11:00 – 15:00 Hrs.)', 'Tarde (16:00 – 20:00 Hrs.)', 'Noche (21:00 – 23:00 Hrs.)']
df['Horario_Normalizado'] = df['Horario_actividades'].apply(lambda x: x if x in horarios_validos else np.nan)

# 4. Expandir Columnas Múltiples a Columnas Binarias (One-Hot Encoding para Tablas Dinámicas)
# Deportes
deportes_map = {
    'Fútbol': ['fútbol', 'futbol', 'soccer'],
    'Básquetbol': ['básquetbol', 'basquetbol'],
    'Voleibol': ['voleibol'],
    'Tenis': ['tenis'],
    'Atletismo': ['atletismo'],
    'Skateboarding': ['skateboarding', 'skate'],
    'Gimnasio al aire libre': ['gimnasio'],
    'Aerobics_Zumba_Baile': ['aerobics', 'zumba', 'baile'],
    'Ciclismo': ['bicicleta', 'ciclismo'],
    'Natación': ['natación', 'natacion', 'alberca'],
    'Boxeo': ['boxeo']
}

for dep, keywords in deportes_map.items():
    col_name = f'Dep_{dep}'
    df[col_name] = df['Deporte_actividades_practicas'].fillna('').str.lower().apply(lambda x: 1 if any(k in x for k in keywords) else 0)

# Eventos
eventos_map = ['Conciertos', 'Torneos deportivos', 'Exhibiciones de danza', 'Exposiciones de arte', 'Festivales / eventos locales', 'Obras de teatro']
for ev in eventos_map:
    col_name = f'Evento_{ev.split(" ")[0]}' # Simplify column names for Excel
    df[col_name] = df['Eventos_ver'].fillna('').str.lower().apply(lambda x: 1 if ev.lower() in x else 0)

# Entorno (Seguridad)
entorno_map = {
    'Seguridad': 'Seguridad',
    'Limpieza': 'Limpieza',
    'Accesibilidad': 'Accesibilidad',
    'Transporte_Publico': 'Transporte',
    'Espacios_Convivencia': 'Espacios'
}
for col_suffix, keyword in entorno_map.items():
    col_name = f'Entorno_{col_suffix}'
    df[col_name] = df['Entorno_alrededores'].fillna('').apply(lambda x: 1 if keyword in x else 0)

# 5. Seleccionar columnas finales y limpias para exportar a Excel
columnas_export = [
    'Edad', 'Sexo', 'Ocupacion_Normalizada', 'Medio_Normalizado', 
    'Horario_Normalizado', 'frec_part_actividades'
] + [c for c in df.columns if c.startswith('Dep_') or c.startswith('Evento_') or c.startswith('Entorno_')]

df_final = df[columnas_export]

# Exportar a Excel
output_path = '/Users/ulises/Desktop/SERVICIOS/Base_Datos_Gubernamental_Dashboard.xlsx'
df_final.to_excel(output_path, index=False, engine='openpyxl')

print(f"✅ Excel dinámico generado: {output_path}")
