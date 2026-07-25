import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from collections import Counter

# Configuración de página
st.set_page_config(page_title="Dashboard Gubernamental de Espacios Públicos", layout="wide")
# Título
st.title("🏛️ Tablero Ejecutivo: Diseño Participativo de Espacios Públicos")
st.markdown("Plataforma interactiva para fundamentar presupuesto y diseño urbano basado en evidencia y participación ciudadana.")

# ─── Helpers de visibilidad ───────────────────────────────────────────────────
PALETA = ['#98989a', '#707272', '#D4C19C', '#B38E5D', '#9D2449', '#621132']

def aplicar_texto_barras(fig, font_size=13, color='black'):
    """
    Pone los textos (porcentajes) SIEMPRE visibles en primer plano.
    Si la barra es muy corta, el texto queda fuera; si no, dentro.
    cliponaxis=False evita que sean cortados por el eje.
    """
    fig.update_traces(
        textposition='outside',
        textfont_size=font_size,
        textfont_color=color,
        cliponaxis=False,
    )
    return fig

def bar_h(df_plot, y_col, x_col='Porcentaje', text_col='Texto'):
    """Barra horizontal estándar con porcentajes siempre visibles."""
    fig = px.bar(
        df_plot, y=y_col, x=x_col, orientation='h',
        text=text_col,
        color=x_col,
        color_continuous_scale=PALETA,
    )
    # Ampliar margen derecho para que el texto externo no sea cortado
    fig = aplicar_texto_barras(fig)
    fig.update_layout(
        coloraxis_showscale=False,
        showlegend=False,
        yaxis={'categoryorder': 'total ascending'},
        xaxis_title="% de Encuestados",
        yaxis_title="",
        margin=dict(r=80, t=30, b=30),
    )
    # Asegurar que el eje X tenga espacio extra para el texto externo
    if not df_plot.empty:
        max_val = df_plot[x_col].max()
        fig.update_xaxes(range=[0, min(max_val * 1.25, 100)])
    return fig

def bar_v(df_plot, x_col, y_col='Porcentaje', text_col='Texto', color_map=None):
    """Barra vertical estándar con porcentajes siempre visibles."""
    kwargs = dict(x=x_col, y=y_col, text=text_col, color=x_col)
    if color_map:
        kwargs['color_discrete_map'] = color_map
        kwargs.pop('color')
        kwargs['color'] = x_col
    fig = px.bar(df_plot, **kwargs,
                 color_discrete_map=color_map,
                 color_continuous_scale=PALETA if not color_map else None)
    fig = aplicar_texto_barras(fig)
    fig.update_layout(
        coloraxis_showscale=False,
        showlegend=False,
        xaxis_title="",
        yaxis_title="Porcentaje (%)",
        margin=dict(t=60, b=30),
    )
    if not df_plot.empty:
        max_val = df_plot[y_col].max()
        fig.update_yaxes(range=[0, min(max_val * 1.3, 105)])
    return fig

# ─── Carga de datos ──────────────────────────────────────────────────────────
@st.cache_data
def load_data():
    file_path = 'Diseño_Participativo_para_Espacios_Públicos_-_all_versions_-_labels_-_2026-02-19-.csv'
    df = pd.read_csv(file_path)
    df.replace('Sin datos', np.nan, inplace=True)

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

    df['Ocupacion'] = df['Ocupacion'].apply(normalizar_ocupacion)
    df['Medio_principal'] = df['Medio_principal'].apply(normalizar_medio)

    horarios_validos = ['Mañana (6:00 – 10:00 Hrs.)', 'Mediodía (11:00 – 15:00 Hrs.)', 'Tarde (16:00 – 20:00 Hrs.)', 'Noche (21:00 – 23:00 Hrs.)']
    df['Horario_actividades'] = df['Horario_actividades'].apply(lambda x: x if x in horarios_validos else np.nan)

    def parse_deportes(val):
        if pd.isna(val): return []
        v = str(val).strip(); vl = v.lower(); found = []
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
        if 'otro' in vl and len(found) == 0: found.append('Otro')
        return found

    df['deportes_lista'] = df['Deporte_actividades_practicas'].apply(parse_deportes)

    EVENTOS_CANONICOS = ['Conciertos', 'Torneos deportivos', 'Exhibiciones de danza', 'Exposiciones de arte', 'Festivales / eventos locales', 'Obras de teatro']
    def parse_eventos(val):
        if pd.isna(val): return []
        v = str(val).strip()
        found = [ev for ev in EVENTOS_CANONICOS if ev.lower() in v.lower()]
        if 'otro' in v.lower() and len(found) == 0: found.append('Otro')
        return found
    df['eventos_lista'] = df['Eventos_ver'].apply(parse_eventos)

    ENTORNO_MAP = {'Seguridad': 'Seguridad (vigilancia / prevención)', 'Limpieza': 'Limpieza y mantenimiento', 'Accesibilidad': 'Accesibilidad peatonal', 'Transporte': 'Transporte público cercano', 'Espacios': 'Espacios de convivencia'}
    def parse_entorno(val):
        if pd.isna(val): return []
        v = str(val)
        return [label for keyword, label in ENTORNO_MAP.items() if keyword in v]
    df['entorno_lista'] = df['Entorno_alrededores'].apply(parse_entorno)

    return df

try:
    df_original = load_data()
except Exception as e:
    st.error(f"Error al cargar los datos: {e}. Asegúrate de que el CSV esté en la misma carpeta.")
    st.stop()

# ─── Sidebar ──────────────────────────────────────────────────────────────────
st.sidebar.header("Filtros Dinámicos")
st.sidebar.write("Cruza datos y observa cómo cambian las gráficas.")

opciones_sexo = list(df_original['Sexo'].dropna().unique())
sexo_filtro = st.sidebar.multiselect("👥 Filtrar por Sexo", options=opciones_sexo, default=opciones_sexo)

opciones_edad = list(df_original['Edad'].dropna().unique())
edad_filtro = st.sidebar.multiselect("🎂 Filtrar por Edad", options=opciones_edad, default=opciones_edad)

opciones_horario = list(df_original['Horario_actividades'].dropna().unique())
horario_filtro = st.sidebar.multiselect("🕒 Filtro de Horario Preferido", options=opciones_horario, default=opciones_horario)

df = df_original[
    (df_original['Sexo'].isin(sexo_filtro)) &
    (df_original['Edad'].isin(edad_filtro)) &
    (df_original['Horario_actividades'].isin(horario_filtro) | df_original['Horario_actividades'].isna())
]
total_n = len(df)

st.write(f"**Total de encuestados bajo estos filtros:** {total_n} (de {len(df_original)})")

if total_n == 0:
    st.warning("No hay datos para los filtros seleccionados.")
    st.stop()

# ─── Función multi-valor ──────────────────────────────────────────────────────
def calc_multi(col_name):
    c = Counter()
    for lista in df[col_name]: c.update(lista)
    res = pd.DataFrame.from_dict(c, orient='index').reset_index()
    if len(res) == 0: return pd.DataFrame(columns=['Categoria', 'Conteo', 'Porcentaje'])
    res.columns = ['Categoria', 'Conteo']
    res['Porcentaje'] = ((res['Conteo'] / total_n) * 100).round(1)
    return res.sort_values('Porcentaje', ascending=True)

def prep(df_perc, cat_col):
    """Añade columna Texto a un dataframe de porcentaje."""
    df_perc['Porcentaje'] = (df_perc['Porcentaje'] * 100).round(1) if df_perc['Porcentaje'].max() <= 1.0 else df_perc['Porcentaje'].round(1)
    df_perc['Texto'] = df_perc['Porcentaje'].astype(str) + "%"
    return df_perc

# ─── Tabs ─────────────────────────────────────────────────────────────────────
tab1, tab2, tab3 = st.tabs(["👥 Demografía y Movilidad", "⏰ Uso del Espacio", "🏗️ Demandas y Entorno CPTED"])

with tab1:
    st.markdown("### Perfil del Ciudadano")
    col1, col2 = st.columns(2)

    with col1:
        st.subheader("Distribución por Edad (%)")
        age_perc = df['Edad'].value_counts(normalize=True).reset_index()
        age_perc.columns = ['Edad', 'Porcentaje']
        age_perc = prep(age_perc, 'Edad')
        st.plotly_chart(bar_h(age_perc, 'Edad'), use_container_width=True)

    with col2:
        st.subheader("Distribución por Sexo (%)")
        sex_perc = df['Sexo'].value_counts(normalize=True).reset_index()
        sex_perc.columns = ['Sexo', 'Porcentaje']
        sex_perc['Porcentaje'] = (sex_perc['Porcentaje'] * 100).round(1)
        color_map_sexo = {'Mujer': '#621132', 'Hombre': '#B38E5D', 'Prefiero no decir': '#707272'}
        fig_sex = px.pie(sex_perc, names='Sexo', values='Porcentaje', color='Sexo', color_discrete_map=color_map_sexo)
        fig_sex.update_traces(
            textposition='outside',
            textinfo='percent+label',
            textfont_size=14,
            pull=[0.05] * len(sex_perc),
        )
        fig_sex.update_layout(showlegend=True, margin=dict(t=40, b=40, l=20, r=20))
        st.plotly_chart(fig_sex, use_container_width=True)

    st.divider()
    st.markdown("### Movilidad Urbana y Ocupación")
    col3, col4 = st.columns(2)

    with col3:
        st.subheader("Medio de Transporte Principal (%)")
        medio_perc = df['Medio_principal'].value_counts(normalize=True).reset_index()
        medio_perc.columns = ['Medio', 'Porcentaje']
        medio_perc = prep(medio_perc, 'Medio')
        st.plotly_chart(bar_h(medio_perc, 'Medio'), use_container_width=True)

    with col4:
        st.subheader("Ocupación Principal (%)")
        ocup_perc = df['Ocupacion'].value_counts(normalize=True).reset_index().head(8)
        ocup_perc.columns = ['Ocupacion', 'Porcentaje']
        ocup_perc = prep(ocup_perc, 'Ocupacion')
        st.plotly_chart(bar_h(ocup_perc, 'Ocupacion'), use_container_width=True)

with tab2:
    st.markdown("### Patrones de Visita y Permanencia")
    colH, colF = st.columns(2)

    with colH:
        st.subheader("🕒 Horarios de Mayor Afluencia (%)")
        if not df['Horario_actividades'].dropna().empty:
            hor_perc = df['Horario_actividades'].value_counts(normalize=True).reset_index()
            hor_perc.columns = ['Horario', 'Porcentaje']
            hor_perc = prep(hor_perc, 'Horario')
            st.plotly_chart(bar_h(hor_perc, 'Horario'), use_container_width=True)
        else:
            st.info("Sin datos de Horario para este filtro.")

    with colF:
        st.subheader("📅 Frecuencia de Asistencia (%)")
        if not df['frec_part_actividades'].dropna().empty:
            frec_perc = df['frec_part_actividades'].value_counts(normalize=True).reset_index()
            frec_perc.columns = ['Frecuencia', 'Porcentaje']
            frec_perc = prep(frec_perc, 'Frecuencia')
            st.plotly_chart(bar_h(frec_perc, 'Frecuencia'), use_container_width=True)
        else:
            st.info("Sin datos de Frecuencia para este filtro.")

with tab3:
    st.markdown("### Necesidades Programáticas (Qué hacer en el espacio)")
    col5, col6 = st.columns(2)

    with col5:
        st.subheader("🏃‍♀️ Deportes y Actividades Físicas")
        st.caption("Porcentaje de encuestados que solicitan cada actividad.")
        dep_df = calc_multi('deportes_lista').tail(10).copy()
        dep_df['Texto'] = dep_df['Porcentaje'].astype(str) + "%"
        fig_dep = px.bar(dep_df, y='Categoria', x='Porcentaje', orientation='h', text='Texto',
                         color='Porcentaje', color_continuous_scale=PALETA)
        fig_dep = aplicar_texto_barras(fig_dep)
        fig_dep.update_layout(coloraxis_showscale=False, yaxis={'categoryorder': 'total ascending'},
                              yaxis_title="", xaxis_title="%",
                              margin=dict(r=80))
        if not dep_df.empty:
            fig_dep.update_xaxes(range=[0, min(dep_df['Porcentaje'].max() * 1.25, 100)])
        st.plotly_chart(fig_dep, use_container_width=True)

    with col6:
        st.subheader("🎭 Eventos Culturales y Sociales")
        st.caption("Porcentaje de encuestados que solicitan cada evento.")
        ev_df = calc_multi('eventos_lista').copy()
        ev_df['Texto'] = ev_df['Porcentaje'].astype(str) + "%"
        fig_ev = px.bar(ev_df, y='Categoria', x='Porcentaje', orientation='h', text='Texto',
                        color='Porcentaje', color_continuous_scale=PALETA)
        fig_ev = aplicar_texto_barras(fig_ev)
        fig_ev.update_layout(coloraxis_showscale=False, yaxis={'categoryorder': 'total ascending'},
                             yaxis_title="", xaxis_title="%",
                             margin=dict(r=80))
        if not ev_df.empty:
            fig_ev.update_xaxes(range=[0, min(ev_df['Porcentaje'].max() * 1.25, 100)])
        st.plotly_chart(fig_ev, use_container_width=True)

    st.divider()

    st.subheader("🚨 Exigencias del Entorno CPTED (Desarrollo y Diseño Urbano)")
    st.write("Identifica las mayores carencias que percibe la ciudadanía respecto a la seguridad y accesibilidad.")
    ent_df = calc_multi('entorno_lista').copy()
    ent_df['Texto'] = ent_df['Porcentaje'].astype(str) + "%"
    fig_ent = px.bar(ent_df, x='Categoria', y='Porcentaje', text='Texto',
                     color='Porcentaje', color_continuous_scale=PALETA)
    fig_ent = aplicar_texto_barras(fig_ent)
    fig_ent.update_layout(coloraxis_showscale=False, xaxis={'categoryorder': 'total ascending'},
                          xaxis_title="", yaxis_title="Porcentaje de la Población (%)",
                          margin=dict(t=60))
    if not ent_df.empty:
        fig_ent.update_yaxes(range=[0, min(ent_df['Porcentaje'].max() * 1.3, 105)])
    st.plotly_chart(fig_ent, use_container_width=True)

    st.divider()

    # Perspectiva de Género en la Seguridad
    st.subheader("🚺 Perspectiva de Género: Exigencia de Seguridad")
    st.caption("¿Qué porcentaje de mujeres y de hombres exigen como máxima prioridad la Seguridad del Espacio?")
    df['Exige_Seguridad'] = df['entorno_lista'].apply(lambda x: 1 if "Seguridad (vigilancia / prevención)" in x else 0)

    perc_seg = df.groupby('Sexo')['Exige_Seguridad'].mean() * 100
    perc_seg = perc_seg[perc_seg.index.isin(['Mujer', 'Hombre'])].reset_index()
    perc_seg.columns = ['Sexo', 'Porcentaje']

    col7, col8 = st.columns([2, 1])
    with col7:
        perc_seg['Texto'] = perc_seg['Porcentaje'].round(1).astype(str) + "%"
        color_map_sexo = {'Mujer': '#621132', 'Hombre': '#B38E5D'}
        fig_seg = px.bar(perc_seg, x='Sexo', y='Porcentaje', text='Texto', color='Sexo',
                         color_discrete_map=color_map_sexo)
        fig_seg = aplicar_texto_barras(fig_seg)
        fig_seg.update_layout(xaxis={'categoryorder': 'total ascending'}, showlegend=False,
                              xaxis_title="", yaxis_title="% del grupo que exige seguridad",
                              yaxis={'range': [0, 105]},
                              margin=dict(t=60))
        media_general = df['Exige_Seguridad'].mean() * 100
        fig_seg.add_hline(y=media_general, line_dash="dash", line_color="red",
                          annotation_text=f"Media General ({media_general:.1f}%)",
                          annotation_position="top right")
        st.plotly_chart(fig_seg, use_container_width=True)

    with col8:
        st.info("**💡 Insight Gubernamental CPTED:**\n\nLas mujeres suelen requerir mayor certeza en alumbrado perimetral y botones de pánico. Diseñar el espacio considerando estas prioridades incrementa directamente el uso familiar del lugar al infundir confianza.")

    st.divider()

    st.subheader("📊 Tabla Ejecutiva de Resultados Activos")
    st.markdown("Los siguientes datos reflejan porcentajes exactos de las personas representadas actualmente en los filtros superiores.")
    with st.expander("Ver Resumen Completo Descargable", expanded=False):
        st.dataframe(df[['Edad', 'Sexo', 'Ocupacion', 'Medio_principal', 'Horario_actividades', 'frec_part_actividades']].describe(include='all'), use_container_width=True)

        st.write("### Frecuencia de Atributos de Interés")
        resumen_deportes = calc_multi('deportes_lista').sort_values('Porcentaje', ascending=False).set_index('Categoria')
        resumen_eventos = calc_multi('eventos_lista').sort_values('Porcentaje', ascending=False).set_index('Categoria')
        resumen_entorno = ent_df.sort_values('Porcentaje', ascending=False).set_index('Categoria')

        colA, colB, colC = st.columns(3)
        with colA:
            st.write("**Deportes y Actividades Físicas**")
            st.dataframe(resumen_deportes[['Conteo', 'Porcentaje']].style.format({"Porcentaje": "{:.1f}%"}), use_container_width=True)
        with colB:
            st.write("**Eventos Culturales**")
            st.dataframe(resumen_eventos[['Conteo', 'Porcentaje']].style.format({"Porcentaje": "{:.1f}%"}), use_container_width=True)
        with colC:
            st.write("**Exigencias Entorno**")
            st.dataframe(resumen_entorno[['Conteo', 'Porcentaje']].style.format({"Porcentaje": "{:.1f}%"}), use_container_width=True)
