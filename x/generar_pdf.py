"""
generar_pdf.py
Genera un reporte PDF con todas las estadísticas del dashboard.
Ejecutar: python generar_pdf.py
"""
import pandas as pd
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from collections import Counter
from fpdf import FPDF
import os
import tempfile
from datetime import date

# ─── Configuración ────────────────────────────────────────────────────────────
CSV_PATH = 'Diseño_Participativo_para_Espacios_Públicos_-_all_versions_-_labels_-_2026-02-19-.csv'
OUTPUT_PDF = 'Reporte_Espacios_Publicos.pdf'
PALETA = ['#9D2449', '#621132', '#B38E5D', '#D4C19C', '#707272', '#98989a']
COLOR_BARRA = '#9D2449'
COLOR_ACENTO = '#B38E5D'

# ─── Carga y limpieza ─────────────────────────────────────────────────────────
df = pd.read_csv(CSV_PATH)
df.replace('Sin datos', np.nan, inplace=True)

def normalizar_ocupacion(val):
    if pd.isna(val): return np.nan
    vl = str(val).strip().lower()
    if str(val).strip() in ['Hogar', 'Estudiante', 'Profesionista', 'Profesor / Profesora',
                             'Obrero / Oficio', 'Trabajador independiente', 'Trabajador del Campo',
                             'Pensionado o Jubilado']: return str(val).strip()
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

df['Ocupacion'] = df['Ocupacion'].apply(normalizar_ocupacion)
df['Medio_principal'] = df['Medio_principal'].apply(normalizar_medio)
horarios_validos = ['Mañana (6:00 – 10:00 Hrs.)', 'Mediodía (11:00 – 15:00 Hrs.)',
                    'Tarde (16:00 – 20:00 Hrs.)', 'Noche (21:00 – 23:00 Hrs.)']
df['Horario_actividades'] = df['Horario_actividades'].apply(lambda x: x if x in horarios_validos else np.nan)

def parse_deportes(val):
    if pd.isna(val): return []
    vl = str(val).lower(); found = []
    if 'fútbol' in vl or 'futbol' in vl or 'soccer' in vl: found.append('Fútbol')
    if 'básquetbol' in vl or 'basquetbol' in vl: found.append('Básquetbol')
    if 'voleibol' in vl: found.append('Voleibol')
    if 'tenis' in vl: found.append('Tenis')
    if 'atletismo' in vl: found.append('Atletismo')
    if 'skateboarding' in vl or 'skate' in vl: found.append('Skateboarding')
    if 'gimnasio' in vl: found.append('Gimnasio al aire libre')
    if 'aerobics' in vl or 'zumba' in vl or 'baile' in vl: found.append('Aerobics / Zumba / Baile')
    if 'bicicleta' in vl or 'ciclismo' in vl: found.append('Ciclismo')
    if 'natación' in vl or 'natacion' in vl or 'alberca' in vl: found.append('Natación')
    if 'boxeo' in vl: found.append('Boxeo')
    if 'otro' in vl and not found: found.append('Otro')
    return found

EVENTOS_CANONICOS = ['Conciertos', 'Torneos deportivos', 'Exhibiciones de danza',
                     'Exposiciones de arte', 'Festivales / eventos locales', 'Obras de teatro']
def parse_eventos(val):
    if pd.isna(val): return []
    v = str(val)
    found = [ev for ev in EVENTOS_CANONICOS if ev.lower() in v.lower()]
    if 'otro' in v.lower() and not found: found.append('Otro')
    return found

ENTORNO_MAP = {'Seguridad': 'Seguridad (vigilancia / prevención)',
               'Limpieza': 'Limpieza y mantenimiento',
               'Accesibilidad': 'Accesibilidad peatonal',
               'Transporte': 'Transporte público cercano',
               'Espacios': 'Espacios de convivencia'}
def parse_entorno(val):
    if pd.isna(val): return []
    v = str(val)
    return [label for keyword, label in ENTORNO_MAP.items() if keyword in v]

df['deportes_lista'] = df['Deporte_actividades_practicas'].apply(parse_deportes)
df['eventos_lista'] = df['Eventos_ver'].apply(parse_eventos)
df['entorno_lista'] = df['Entorno_alrededores'].apply(parse_entorno)

total_n = len(df)

def calc_multi(col_name, df_=None):
    if df_ is None: df_ = df
    c = Counter()
    for lista in df_[col_name]: c.update(lista)
    res = pd.DataFrame.from_dict(c, orient='index').reset_index()
    if len(res) == 0: return pd.DataFrame(columns=['Categoria', 'Conteo', 'Porcentaje'])
    res.columns = ['Categoria', 'Conteo']
    res['Porcentaje'] = ((res['Conteo'] / total_n) * 100).round(1)
    return res.sort_values('Porcentaje', ascending=True)

# ─── Helpers de gráficas ──────────────────────────────────────────────────────
def color_gradient(n, palette=PALETA):
    """Devuelve n colores distribuidos en la paleta."""
    import matplotlib.colors as mcolors
    colors = []
    for i in range(n):
        idx = int(i / max(n - 1, 1) * (len(palette) - 1))
        colors.append(palette[idx])
    return colors

def fig_barh(categorias, porcentajes, titulo, xlabel='% de Encuestados', figsize=(8, 3.5)):
    fig, ax = plt.subplots(figsize=figsize)
    n = len(categorias)
    colors = color_gradient(n)
    bars = ax.barh(categorias, porcentajes, color=colors, edgecolor='white', linewidth=0.5)
    max_val = max(porcentajes) if porcentajes else 1
    ax.set_xlim(0, min(max_val * 1.30, 100))
    for bar, pct in zip(bars, porcentajes):
        ax.text(bar.get_width() + max_val * 0.015, bar.get_y() + bar.get_height() / 2,
                f'{pct:.1f}%', va='center', ha='left', fontsize=9, fontweight='bold', color='#333333')
    ax.set_xlabel(xlabel, fontsize=9)
    ax.set_title(titulo, fontsize=11, fontweight='bold', color='#621132', pad=8)
    ax.spines[['top', 'right']].set_visible(False)
    ax.tick_params(axis='y', labelsize=8)
    fig.tight_layout()
    return fig

def fig_pie(labels, values, titulo, colors_map=None):
    fig, ax = plt.subplots(figsize=(5, 4))
    default_colors = ['#621132', '#B38E5D', '#707272', '#D4C19C']
    if colors_map:
        colors = [colors_map.get(l, default_colors[i % len(default_colors)]) for i, l in enumerate(labels)]
    else:
        colors = default_colors[:len(labels)]
    wedges, texts, autotexts = ax.pie(
        values, labels=labels, colors=colors, autopct='%1.1f%%',
        startangle=90, pctdistance=0.75,
        wedgeprops=dict(edgecolor='white', linewidth=2)
    )
    for t in autotexts:
        t.set_fontsize(10); t.set_fontweight('bold'); t.set_color('white')
    ax.set_title(titulo, fontsize=11, fontweight='bold', color='#621132', pad=8)
    fig.tight_layout()
    return fig

def fig_barv(categorias, porcentajes, titulo, colors_map=None):
    fig, ax = plt.subplots(figsize=(6, 4))
    default_colors = ['#621132', '#B38E5D', '#707272', '#D4C19C']
    if colors_map:
        colors = [colors_map.get(c, default_colors[i % len(default_colors)]) for i, c in enumerate(categorias)]
    else:
        n = len(categorias)
        colors = color_gradient(n)
    bars = ax.bar(categorias, porcentajes, color=colors, edgecolor='white', linewidth=0.5)
    max_val = max(porcentajes) if porcentajes else 1
    ax.set_ylim(0, min(max_val * 1.35, 105))
    for bar, pct in zip(bars, porcentajes):
        ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + max_val * 0.02,
                f'{pct:.1f}%', ha='center', va='bottom', fontsize=10, fontweight='bold', color='#333333')
    ax.set_ylabel('Porcentaje (%)', fontsize=9)
    ax.set_title(titulo, fontsize=11, fontweight='bold', color='#621132', pad=8)
    ax.spines[['top', 'right']].set_visible(False)
    ax.tick_params(axis='x', labelsize=8)
    fig.tight_layout()
    return fig

def save_fig(fig):
    tmp = tempfile.NamedTemporaryFile(suffix='.png', delete=False)
    fig.savefig(tmp.name, dpi=150, bbox_inches='tight')
    plt.close(fig)
    return tmp.name

# ─── Preparar datos ───────────────────────────────────────────────────────────
age_perc = df['Edad'].value_counts(normalize=True).reset_index()
age_perc.columns = ['Edad', 'Porcentaje']
age_perc['Porcentaje'] = (age_perc['Porcentaje'] * 100).round(1)
age_perc = age_perc.sort_values('Porcentaje')

sex_perc = df['Sexo'].value_counts(normalize=True).reset_index()
sex_perc.columns = ['Sexo', 'Porcentaje']
sex_perc['Porcentaje'] = (sex_perc['Porcentaje'] * 100).round(1)

medio_perc = df['Medio_principal'].value_counts(normalize=True).reset_index()
medio_perc.columns = ['Medio', 'Porcentaje']
medio_perc['Porcentaje'] = (medio_perc['Porcentaje'] * 100).round(1)
medio_perc = medio_perc.sort_values('Porcentaje')

ocup_perc = df['Ocupacion'].value_counts(normalize=True).reset_index().head(8)
ocup_perc.columns = ['Ocupacion', 'Porcentaje']
ocup_perc['Porcentaje'] = (ocup_perc['Porcentaje'] * 100).round(1)
ocup_perc = ocup_perc.sort_values('Porcentaje')

hor_perc = df['Horario_actividades'].value_counts(normalize=True).reset_index()
hor_perc.columns = ['Horario', 'Porcentaje']
hor_perc['Porcentaje'] = (hor_perc['Porcentaje'] * 100).round(1)
hor_perc = hor_perc.sort_values('Porcentaje')

frec_perc = df['frec_part_actividades'].value_counts(normalize=True).reset_index()
frec_perc.columns = ['Frecuencia', 'Porcentaje']
frec_perc['Porcentaje'] = (frec_perc['Porcentaje'] * 100).round(1)
frec_perc = frec_perc.sort_values('Porcentaje')

dep_df = calc_multi('deportes_lista').tail(10)
ev_df  = calc_multi('eventos_lista')
ent_df = calc_multi('entorno_lista')

df['Exige_Seguridad'] = df['entorno_lista'].apply(lambda x: 1 if "Seguridad (vigilancia / prevención)" in x else 0)
perc_seg = df.groupby('Sexo')['Exige_Seguridad'].mean() * 100
perc_seg = perc_seg[perc_seg.index.isin(['Mujer', 'Hombre'])].reset_index()
perc_seg.columns = ['Sexo', 'Porcentaje']
media_general = df['Exige_Seguridad'].mean() * 100

print("✅ Datos procesados. Generando gráficas...")

# ─── Generar imágenes ─────────────────────────────────────────────────────────
imgs = {}

imgs['edad']    = save_fig(fig_barh(age_perc['Edad'].tolist(), age_perc['Porcentaje'].tolist(), 'Distribución por Edad'))
imgs['sexo']    = save_fig(fig_pie(sex_perc['Sexo'].tolist(), sex_perc['Porcentaje'].tolist(), 'Distribución por Sexo',
                                    colors_map={'Mujer': '#621132', 'Hombre': '#B38E5D', 'Prefiero no decir': '#707272'}))
imgs['medio']   = save_fig(fig_barh(medio_perc['Medio'].tolist(), medio_perc['Porcentaje'].tolist(), 'Medio de Transporte Principal'))
imgs['ocup']    = save_fig(fig_barh(ocup_perc['Ocupacion'].tolist(), ocup_perc['Porcentaje'].tolist(), 'Ocupación Principal (Top 8)', figsize=(8, 4)))
imgs['horario'] = save_fig(fig_barh(hor_perc['Horario'].tolist(), hor_perc['Porcentaje'].tolist(), 'Horarios de Mayor Afluencia'))
imgs['frec']    = save_fig(fig_barh(frec_perc['Frecuencia'].tolist(), frec_perc['Porcentaje'].tolist(), 'Frecuencia de Asistencia'))
imgs['dep']     = save_fig(fig_barh(dep_df['Categoria'].tolist(), dep_df['Porcentaje'].tolist(), 'Deportes y Actividades Físicas', xlabel='% que lo solicita', figsize=(8, 4)))
imgs['ev']      = save_fig(fig_barh(ev_df['Categoria'].tolist(), ev_df['Porcentaje'].tolist(), 'Eventos Culturales y Sociales', xlabel='% que lo solicita'))
imgs['ent']     = save_fig(fig_barv(ent_df['Categoria'].tolist(), ent_df['Porcentaje'].tolist(), 'Exigencias del Entorno CPTED'))
imgs['seg']     = save_fig(fig_barv(perc_seg['Sexo'].tolist(), perc_seg['Porcentaje'].tolist(), 'Perspectiva de Género: Exigencia de Seguridad',
                                     colors_map={'Mujer': '#621132', 'Hombre': '#B38E5D'}))

print("✅ Gráficas generadas. Construyendo PDF...")

# ─── Construir PDF ────────────────────────────────────────────────────────────
from fpdf.enums import XPos, YPos

class PDF(FPDF):
    def header(self):
        self.set_fill_color(98, 17, 50)   # #621132
        self.rect(0, 0, 210, 18, 'F')
        self.set_y(3)
        self.set_font('Helvetica', 'B', 11)
        self.set_text_color(255, 255, 255)
        self.cell(0, 12, '  Tablero Ejecutivo: Disenio Participativo de Espacios Publicos',
                  new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        self.set_text_color(0, 0, 0)
        self.ln(2)

    def footer(self):
        self.set_y(-12)
        self.set_font('Helvetica', 'I', 8)
        self.set_text_color(140, 140, 140)
        self.cell(0, 10,
                  f'Reporte generado: {date.today().strftime("%d/%m/%Y")}  |  Pagina {self.page_no()} / {{nb}}',
                  align='C')

    def section_title(self, txt):
        self.set_fill_color(212, 193, 156)   # #D4C19C
        self.set_text_color(98, 17, 50)
        self.set_font('Helvetica', 'B', 12)
        self.cell(0, 8, f'  {txt}', new_x=XPos.LMARGIN, new_y=YPos.NEXT, fill=True)
        self.set_text_color(0, 0, 0)
        self.ln(2)

    def subsection(self, txt):
        self.set_font('Helvetica', 'B', 10)
        self.set_text_color(98, 17, 50)
        self.cell(0, 6, txt, new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        self.set_text_color(0, 0, 0)
        self.ln(1)

    def add_two_imgs(self, img1, img2, h=65):
        y0 = self.get_y()
        self.image(img1, x=10, y=y0, w=93, h=h)
        self.image(img2, x=107, y=y0, w=93, h=h)
        self.set_y(y0 + h + 4)

    def add_full_img(self, img, h=70):
        y0 = self.get_y()
        self.image(img, x=10, y=y0, w=190, h=h)
        self.set_y(y0 + h + 4)

    def kpi_row(self, kpis):
        """kpis: list of (label, value) tuples"""
        w = 190 / len(kpis)
        y0 = self.get_y()
        for label, value in kpis:
            x0 = self.get_x()
            self.set_fill_color(245, 240, 230)
            self.set_draw_color(179, 142, 93)
            self.rect(x0, y0, w - 2, 18, 'FD')
            self.set_xy(x0, y0 + 1)
            self.set_font('Helvetica', 'B', 14)
            self.set_text_color(98, 17, 50)
            self.cell(w - 2, 9, value, align='C')
            self.set_xy(x0, y0 + 10)
            self.set_font('Helvetica', '', 7.5)
            self.set_text_color(80, 80, 80)
            self.cell(w - 2, 5, label, align='C')
            self.set_xy(x0 + w, y0)
        self.set_y(y0 + 22)
        self.set_text_color(0, 0, 0)

pdf = PDF()
pdf.alias_nb_pages()
pdf.set_auto_page_break(auto=True, margin=15)
pdf.add_page()
pdf.set_font('Helvetica', '', 10)

# Portada ----------------------------------------------------
pdf.set_y(25)
pdf.set_font('Helvetica', 'B', 20)
pdf.set_text_color(98, 17, 50)
pdf.cell(0, 12, 'Reporte Estadistico Ejecutivo',
         new_x=XPos.LMARGIN, new_y=YPos.NEXT, align='C')
pdf.set_font('Helvetica', '', 13)
pdf.set_text_color(60, 60, 60)
pdf.cell(0, 8, 'Disenio Participativo para Espacios Publicos',
         new_x=XPos.LMARGIN, new_y=YPos.NEXT, align='C')
pdf.set_font('Helvetica', 'I', 10)
pdf.set_text_color(120, 120, 120)
pdf.cell(0, 6, f'Generado el {date.today().strftime("%d/%m/%Y")}',
         new_x=XPos.LMARGIN, new_y=YPos.NEXT, align='C')
pdf.ln(6)

# KPIs globales
pdf.set_text_color(0, 0, 0)
pdf.set_font('Helvetica', '', 10)
pdf.cell(0, 6, 'Resumen de la muestra:', new_x=XPos.LMARGIN, new_y=YPos.NEXT)
pdf.ln(2)

total_mujeres = len(df[df['Sexo'] == 'Mujer'])
total_hombres = len(df[df['Sexo'] == 'Hombre'])
pct_mujeres = f"{total_mujeres / total_n * 100:.1f}%"
pct_hombres = f"{total_hombres / total_n * 100:.1f}%"

pdf.kpi_row([
    ("Total encuestados", str(total_n)),
    ("Mujeres", pct_mujeres),
    ("Hombres", pct_hombres),
    ("Solicitan Seguridad", f"{media_general:.1f}%"),
])

# Descripcion metodologica
pdf.set_font('Helvetica', '', 9)
pdf.set_text_color(80, 80, 80)
pdf.multi_cell(0, 5,
    "Este reporte presenta el analisis estadistico completo de los datos recopilados mediante encuesta ciudadana. "
    "Los porcentajes reflejan la proporcion del total de encuestados. Las categorias de deportes, eventos y entorno "
    "son de seleccion multiple, por lo que los porcentajes pueden sumar mas del 100%.", align='J')
pdf.set_text_color(0, 0, 0)
pdf.ln(6)

# SECCION 1 — Demografia
pdf.section_title("SECCION 1 - Demografia y Perfil del Ciudadano")
pdf.add_two_imgs(imgs['edad'], imgs['sexo'], h=70)

# SECCION 2 — Movilidad y Ocupacion
pdf.section_title("SECCION 2 - Movilidad Urbana y Ocupacion")
pdf.add_two_imgs(imgs['medio'], imgs['ocup'], h=70)

# SECCION 3 — Uso del espacio
pdf.add_page()
pdf.section_title("SECCION 3 - Patrones de Uso del Espacio")
pdf.add_two_imgs(imgs['horario'], imgs['frec'], h=68)

# SECCION 4 — Demandas
pdf.section_title("SECCION 4 - Demandas Programaticas")
pdf.add_two_imgs(imgs['dep'], imgs['ev'], h=72)

# SECCION 5 — Entorno CPTED
pdf.add_page()
pdf.section_title("SECCION 5 - Exigencias del Entorno CPTED")
pdf.add_full_img(imgs['ent'], h=72)

# SECCION 6 — Genero y Seguridad
pdf.section_title("SECCION 6 - Perspectiva de Genero en Seguridad")
pdf.add_full_img(imgs['seg'], h=72)

# Insight narrativo
pdf.set_font('Helvetica', 'I', 9)
pdf.set_text_color(80, 80, 80)
pdf.set_fill_color(245, 240, 230)
pdf.multi_cell(0, 5,
    f"  Insight CPTED: La media general de demanda de seguridad es {media_general:.1f}%. "
    "Las mujeres tienden a exigir mayor certeza en alumbrado perimetral y mecanismos de emergencia. "
    "Integrar estas prioridades en el diseno incrementa el uso familiar del espacio publico.",
    fill=True, align='J')

# Tabla resumen
pdf.add_page()
pdf.section_title("SECCION 7 - Tablas de Resumen Estadistico")

def ascii_safe(s):
    """Remove non-latin-1 characters to keep fpdf happy."""
    return s.encode('latin-1', errors='replace').decode('latin-1')

def tabla_simple(pdf, titulo, df_tabla, col1, col2='Porcentaje'):
    pdf.set_font('Helvetica', 'B', 9)
    pdf.set_text_color(98, 17, 50)
    pdf.cell(0, 6, titulo, new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.set_font('Helvetica', 'B', 8.5)
    pdf.set_fill_color(212, 193, 156)
    pdf.set_text_color(0, 0, 0)
    pdf.cell(120, 6, col1, fill=True, border=1)
    pdf.cell(30, 6, col2, fill=True, border=1, new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.set_font('Helvetica', '', 8.5)
    for _, row in df_tabla.sort_values(col2, ascending=False).iterrows():
        pdf.cell(120, 6, ascii_safe(str(row[col1])[:55]), border=1)
        pdf.cell(30, 6, f"{row[col2]:.1f}%", border=1, new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.ln(3)

tabla_simple(pdf, "Distribucion por Edad", age_perc, 'Edad')
tabla_simple(pdf, "Distribucion por Sexo", sex_perc, 'Sexo')
tabla_simple(pdf, "Medio de Transporte", medio_perc, 'Medio')
tabla_simple(pdf, "Ocupacion (Top 8)", ocup_perc, 'Ocupacion')

pdf.add_page()
tabla_simple(pdf, "Horarios de Afluencia", hor_perc, 'Horario')
tabla_simple(pdf, "Frecuencia de Asistencia", frec_perc, 'Frecuencia')
tabla_simple(pdf, "Deportes y Actividades", dep_df, 'Categoria')
tabla_simple(pdf, "Eventos Culturales", ev_df, 'Categoria')
tabla_simple(pdf, "Exigencias Entorno CPTED", ent_df, 'Categoria')
tabla_simple(pdf, "Seguridad por Genero", perc_seg, 'Sexo')

# Guardar ——————————————————————————————————————————————
pdf.output(OUTPUT_PDF)
print(f"\n✅ PDF generado exitosamente: {OUTPUT_PDF}")

# Limpiar temporales
for path in imgs.values():
    try: os.unlink(path)
    except: pass
