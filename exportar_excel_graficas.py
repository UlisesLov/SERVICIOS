import pandas as pd
import os

def crear_excel_con_graficas():
    # Rutas de archivos
    archivo_csv = "data/resultados_analisis/comunidades_unificadas.csv"
    archivo_excel = "data/resultados_analisis/dashboard_comunidades.xlsx"
    
    # 1. Leer los datos del CSV
    print(f"Leyendo datos de {archivo_csv}...")
    try:
        df = pd.read_csv(archivo_csv)
    except FileNotFoundError:
        print(f"Error: No se encontró el archivo {archivo_csv}. Asegúrate de estar en la carpeta correcta.")
        return

    # Limpieza de datos
    df = df.fillna('Sin Dato')
    
    # 2. Preparar hojas de resumen para las gráficas
    resumen_pueblos = df[df['Pueblo_Indigena'] != 'Sin Dato']['Pueblo_Indigena'].value_counts().reset_index()
    resumen_pueblos.columns = ['Pueblo Indígena', 'Cantidad de Comunidades']
    
    resumen_municipios = df['Municipio'].value_counts().reset_index()
    resumen_municipios.columns = ['Municipio', 'Cantidad de Comunidades']
    
    resumen_inpi = df['En_INPI'].value_counts().reset_index()
    resumen_inpi.columns = ['En INPI', 'Cantidad']
    
    resumen_estado = df['Estado'].value_counts().reset_index()
    resumen_estado.columns = ['Estado (Categoría)', 'Cantidad']

    # Cálculo de KPIs (Indicadores Clave de Rendimiento)
    total_comunidades = len(df)
    total_inpi = len(df[df['En_INPI'] == 'Sí'])
    total_muni = len(df[df['En_Municipal'] == 'Sí'])
    total_municipios_unicos = df['Municipio'].nunique()

    # 3. Crear el archivo Excel utilizando el motor XlsxWriter
    print(f"Generando Dashboard Profesional en {archivo_excel}...")
    with pd.ExcelWriter(archivo_excel, engine='xlsxwriter') as writer:
        
        workbook = writer.book
        
        # Crear la hoja DASHBOARD PRIMERO para que sea la primera pestaña
        ws_dash = workbook.add_worksheet('DASHBOARD')
        
        # a) Guardar los DataFrames en diferentes hojas
        # La hoja "Base de Datos" será visible y tendrá filtros avanzados
        df.to_excel(writer, sheet_name='Base de Datos', index=False)
        
        # Hojas de datos auxiliares (las ocultaremos después)
        resumen_pueblos.to_excel(writer, sheet_name='Datos_Pueblos', index=False)
        resumen_municipios.to_excel(writer, sheet_name='Datos_Municipios', index=False)
        resumen_estado.to_excel(writer, sheet_name='Datos_Estado', index=False)
        
        # =========================================================================
        # CONFIGURACIÓN HOJA 1: BASE DE DATOS (CON FILTROS AVANZADOS)
        # =========================================================================
        ws_bd = writer.sheets['Base de Datos']
        ws_bd.set_zoom(90)
        ws_bd.freeze_panes(1, 0) # Congelar la primera fila para que siempre se vea el encabezado
        
        # Obtener rango para la tabla
        max_row, max_col = df.shape
        col_names = [{'header': col} for col in df.columns]
        
        # Agregar una Tabla de Excel (ListObject)
        # Esto automáticamente añade el mejor sistema de autofiltros y formato profesional a los datos.
        ws_bd.add_table(0, 0, max_row, max_col - 1, {
            'columns': col_names,
            'name': 'TablaComunidades',
            'style': 'Table Style Medium 9' # Estilo azul corporativo
        })
        
        # Ajustar ancho de columnas automáticamente en Base de Datos
        for i, col in enumerate(df.columns):
            column_len = max(df[col].astype(str).map(len).max(), len(col)) + 4
            ws_bd.set_column(i, i, column_len)

        # =========================================================================
        # CONFIGURACIÓN HOJA 2: DASHBOARD ESTATAL PROFESIONAL
        # =========================================================================
        # La hoja DASHBOARD ya fue creada al inicio para que esté de primera
        
        ws_dash.hide_gridlines(2) # Ocultar líneas de cuadrícula para aspecto más limpio
        ws_dash.set_zoom(85)
        
        # Estilos y Formatos
        fmt_title = workbook.add_format({
            'bold': True, 'font_size': 26, 'font_color': 'white',
            'bg_color': '#133544', 'align': 'center', 'valign': 'vcenter'
        })
        fmt_kpi_title = workbook.add_format({
            'bold': True, 'font_size': 13, 'font_color': 'white',
            'bg_color': '#1F4E79', 'align': 'center', 'valign': 'vcenter',
            'border': 1
        })
        fmt_kpi_value = workbook.add_format({
            'bold': True, 'font_size': 24, 'font_color': '#133544',
            'bg_color': '#DDEBF7', 'align': 'center', 'valign': 'vcenter',
            'border': 1
        })
        fmt_instruccion = workbook.add_format({
            'italic': True, 'font_size': 11, 'font_color': '#595959',
            'align': 'center', 'valign': 'vcenter'
        })
        
        # Título Principal del Dashboard
        ws_dash.merge_range('B2:Q4', '📊 DASHBOARD ESTATAL: ANÁLISIS DE COMUNIDADES INDÍGENAS', fmt_title)
        ws_dash.merge_range('B5:Q5', 'Para filtrar datos específicos (por Municipio, INPI, etc.), use la pestaña "Base de Datos". Las gráficas resumen todo el Estado.', fmt_instruccion)
        
        # KPIs - Indicadores Superiores
        # KPI 1: Total Comunidades
        ws_dash.merge_range('B7:D7', 'TOTAL COMUNIDADES', fmt_kpi_title)
        ws_dash.merge_range('B8:D9', total_comunidades, fmt_kpi_value)
        
        # KPI 2: Municipios Abarcados
        ws_dash.merge_range('F7:H7', 'MUNICIPIOS ESTATALES', fmt_kpi_title)
        ws_dash.merge_range('F8:H9', total_municipios_unicos, fmt_kpi_value)
        
        # KPI 3: Comunidades en INPI
        ws_dash.merge_range('J7:L7', 'REGISTRADAS EN INPI', fmt_kpi_title)
        ws_dash.merge_range('J8:L9', total_inpi, fmt_kpi_value)
        
        # KPI 4: Comunidades en Bando Municipal
        ws_dash.merge_range('N7:P7', 'BANDO MUNICIPAL', fmt_kpi_title)
        ws_dash.merge_range('N8:P9', total_muni, fmt_kpi_value)
        
        # --- GRÁFICA 1: Estado de Registros (INPI vs Municipal) ---
        ws_estado = writer.sheets['Datos_Estado']
        chart_estado = workbook.add_chart({'type': 'doughnut'})
        max_row_est = len(resumen_estado)
        chart_estado.add_series({
            'name': 'Distribución por Registro',
            'categories': ['Datos_Estado', 1, 0, max_row_est, 0],
            'values':     ['Datos_Estado', 1, 1, max_row_est, 1],
            'data_labels': {'percentage': True, 'leader_lines': True, 'position': 'outside_end'},
            'points': [
                {'fill': {'color': '#1F4E79'}}, # Azul oscuro
                {'fill': {'color': '#C0504D'}}, # Rojo
                {'fill': {'color': '#9BBB59'}}, # Verde
            ],
        })
        chart_estado.set_title({'name': 'Cobertura Institucional (INPI vs Municipal)', 'name_font': {'size': 14, 'bold': True}})
        chart_estado.set_style(10)
        chart_estado.set_size({'width': 480, 'height': 320})
        ws_dash.insert_chart('B11', chart_estado)
        
        # --- GRÁFICA 2: Top 15 Municipios con más Comunidades ---
        ws_munis = writer.sheets['Datos_Municipios']
        chart_mun = workbook.add_chart({'type': 'bar'})
        # tomamos top 15
        max_row_mun = min(15, len(resumen_municipios))
        chart_mun.add_series({
            'name': 'Comunidades',
            'categories': ['Datos_Municipios', 1, 0, max_row_mun, 0],
            'values':     ['Datos_Municipios', 1, 1, max_row_mun, 1],
            'fill':       {'color': '#2B6B9E'},
            'data_labels': {'value': True}
        })
        chart_mun.set_title({'name': 'Top 15 Municipios con más Comunidades', 'name_font': {'size': 14, 'bold': True}})
        chart_mun.set_legend({'none': True})
        chart_mun.set_size({'width': 650, 'height': 480})
        # Invertir eje Y para que el #1 quede arriba (estilo más natural para Top N)
        chart_mun.set_y_axis({'reverse': True})
        chart_mun.set_x_axis({'major_gridlines': {'visible': True}})
        ws_dash.insert_chart('I11', chart_mun)
        
        # --- GRÁFICA 3: Distribución Histórica por Pueblo Indígena ---
        ws_pueblos = writer.sheets['Datos_Pueblos']
        chart_pueblos = workbook.add_chart({'type': 'pie'})
        max_row_pu = len(resumen_pueblos)
        chart_pueblos.add_series({
            'name': 'Pueblos',
            'categories': ['Datos_Pueblos', 1, 0, max_row_pu, 0],
            'values':     ['Datos_Pueblos', 1, 1, max_row_pu, 1],
            'data_labels': {'percentage': True, 'category': True, 'separator': '\n'}
        })
        chart_pueblos.set_title({'name': 'Distribución por Pueblo Indígena', 'name_font': {'size': 14, 'bold': True}})
        chart_pueblos.set_size({'width': 480, 'height': 320})
        chart_pueblos.set_legend({'none': True})
        ws_dash.insert_chart('B29', chart_pueblos)
        
        # =========================================================================
        # LIMPIEZA Y TOQUES FINALES
        # =========================================================================
        # Ocultar las hojas de datos tabulares (back-end de gráficas) para limpieza
        ws_pueblos.hide()
        ws_munis.hide()
        ws_estado.hide()
        
    print(f"\n¡Dashboard Generado con éxito! Se ha guardado en: {archivo_excel}")
    print("Para aprovechar al máximo:")
    print("1. Abre el Dashboard para ver el panorama general del Estado.")
    print("2. Ve a la pestaña 'Base de Datos' para usar los Filtros Avanzados (por INPI, Municipio, etc).")

if __name__ == "__main__":
    crear_excel_con_graficas()
