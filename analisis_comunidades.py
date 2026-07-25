#!/usr/bin/env python3
"""
╔══════════════════════════════════════════════════════════════════╗
║  ANÁLISIS PROFUNDO: Comunidades Indígenas de Hidalgo           ║
║  Cruce INPI vs Catálogo Municipal                              ║
╚══════════════════════════════════════════════════════════════════╝

Compara datos de:
  - COMUNIDADES_INPI_HIDALGO.csv (fuente INPI federal)
  - Municipal/Hoja1-Tabla 1.csv  (catálogo municipal)

Genera:
  1. Tabla comparativa por municipio
  2. Análisis detallado por comunidad (quién falta en cada fuente)
  3. Detección de variaciones ortográficas (fuzzy matching)
  4. Estadísticas por pueblo indígena
  5. Exporta resultado unificado a CSV
"""

import csv
import re
import os
from collections import defaultdict, Counter
from difflib import SequenceMatcher

# ─── CONFIGURACIÓN ────────────────────────────────────────────────
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
INPI_FILE = os.path.join(BASE_DIR, "data", "COMUNIDADES_INPI_HIDALGO.csv")
MUN_FILE = os.path.join(BASE_DIR, "data", "Municipal", "Hoja1-Tabla 1.csv")
OUTPUT_DIR = os.path.join(BASE_DIR, "data", "resultados_analisis")

# Umbral de similitud para detectar variaciones ortográficas (0.0-1.0)
SIMILITUD_UMBRAL = 0.80

# Mapeo de nombres de municipios entre fuentes
NOMBRE_MAP = {
    "Mixquiahuala de Juárez": "Mixquiahuala",
    "Tula de Allende": "Tula",
    "Tulancingo de Bravo": "Tulancingo",
    "Tepeji del Río de Ocampo": "Tepeji del Río",
}

# ─── COLORES TERMINAL ─────────────────────────────────────────────
class Color:
    HEADER = '\033[95m'
    BLUE = '\033[94m'
    CYAN = '\033[96m'
    GREEN = '\033[92m'
    WARNING = '\033[93m'
    FAIL = '\033[91m'
    END = '\033[0m'
    BOLD = '\033[1m'
    UNDERLINE = '\033[4m'


def titulo(texto, char="═"):
    """Imprime un título con formato."""
    ancho = 70
    print(f"\n{Color.BOLD}{Color.CYAN}╔{char * (ancho - 2)}╗")
    print(f"║  {texto:<{ancho - 4}}║")
    print(f"╚{char * (ancho - 2)}╝{Color.END}\n")


def subtitulo(texto):
    print(f"\n{Color.BOLD}{Color.BLUE}── {texto} {'─' * (60 - len(texto))}{Color.END}\n")


def leer_inpi(filepath):
    """Lee el archivo INPI y devuelve dict {municipio: [comunidades]}."""
    datos = defaultdict(list)
    with open(filepath, 'r', encoding='utf-8-sig') as f:
        reader = csv.reader(f)
        header = next(reader)
        for row in reader:
            if len(row) >= 5:
                pueblo = row[1].strip()
                comunidad = row[2].strip()
                mun_raw = row[4].strip()
                m = re.match(r'\(\d+\)\s*(.*)', mun_raw)
                mun_name = m.group(1).strip() if m else mun_raw
                # Aplicar mapeo de nombres
                mun_name = NOMBRE_MAP.get(mun_name, mun_name)
                datos[mun_name].append({
                    'pueblo': pueblo,
                    'comunidad': comunidad,
                    'fuente': 'INPI'
                })
    return datos


def leer_municipal(filepath):
    """Lee el archivo Municipal y devuelve dict {municipio: [localidades]}."""
    datos = defaultdict(list)
    with open(filepath, 'r', encoding='utf-8-sig') as f:
        reader = csv.reader(f)
        header = next(reader)
        for row in reader:
            if len(row) >= 5:
                mun_name = row[1].strip()
                localidad = row[4].strip()
                clave = row[3].strip() if len(row) > 3 else ''
                numeracion = row[2].strip() if len(row) > 2 else ''
                if mun_name and localidad:
                    datos[mun_name].append({
                        'localidad': localidad,
                        'clave': clave,
                        'numeracion': numeracion,
                        'fuente': 'Municipal'
                    })
    return datos


def similitud(a, b):
    """Calcula similitud entre dos strings (0-1)."""
    return SequenceMatcher(None, a.lower().strip(), b.lower().strip()).ratio()


def encontrar_variaciones(nombres_inpi, nombres_mun, umbral=SIMILITUD_UMBRAL):
    """Encuentra pares de nombres que son probablemente la misma comunidad."""
    variaciones = []
    for ni in nombres_inpi:
        for nm in nombres_mun:
            sim = similitud(ni, nm)
            if sim >= umbral and sim < 1.0:
                variaciones.append((ni, nm, sim))
    # Ordenar por similitud descendente
    variaciones.sort(key=lambda x: x[2], reverse=True)
    return variaciones


def analisis_municipio_detallado(mun_name, inpi_coms, mun_locs):
    """Análisis detallado de un municipio."""
    inpi_nombres = {c['comunidad'].lower().strip(): c for c in inpi_coms}
    mun_nombres = {l['localidad'].lower().strip(): l for l in mun_locs}

    coinciden = set(inpi_nombres.keys()) & set(mun_nombres.keys())
    solo_inpi = set(inpi_nombres.keys()) - set(mun_nombres.keys())
    solo_mun = set(mun_nombres.keys()) - set(inpi_nombres.keys())
    total_union = len(set(inpi_nombres.keys()) | set(mun_nombres.keys()))

    # Buscar variaciones ortográficas entre las que no coinciden
    variaciones = encontrar_variaciones(list(solo_inpi), list(solo_mun))

    # Pueblos indígenas presentes
    pueblos = Counter(c['pueblo'] for c in inpi_coms)

    return {
        'municipio': mun_name,
        'inpi_total': len(inpi_coms),
        'mun_total': len(mun_locs),
        'coinciden': len(coinciden),
        'coinciden_lista': sorted(coinciden),
        'solo_inpi': len(solo_inpi),
        'solo_inpi_lista': sorted(solo_inpi),
        'solo_mun': len(solo_mun),
        'solo_mun_lista': sorted(solo_mun),
        'total_union': total_union,
        'variaciones': variaciones,
        'pueblos': dict(pueblos),
    }


def imprimir_tabla_comparativa(resultados):
    """Imprime tabla comparativa de todos los municipios."""
    titulo("TABLA COMPARATIVA POR MUNICIPIO")
    
    fmt = f"{'Municipio':<32} {'INPI':>5} {'Mun':>5} {'Coinc':>5} " \
          f"{'SoloINPI':>8} {'SoloMun':>8} {'Unión':>6} {'Pueblos'}"
    print(f"{Color.BOLD}{fmt}{Color.END}")
    print("─" * 100)

    total_inpi = total_mun = total_union = 0
    for r in resultados:
        ci = r['inpi_total']
        cm = r['mun_total']
        co = r['coinciden']
        si = r['solo_inpi']
        sm = r['solo_mun']
        un = r['total_union']
        pueblos_str = ", ".join(f"{k}({v})" for k, v in r['pueblos'].items()) if r['pueblos'] else "—"

        total_inpi += ci
        total_mun += cm
        total_union += un

        # Colorear según diferencia
        if abs(ci - cm) > 10:
            color = Color.FAIL
        elif abs(ci - cm) > 3:
            color = Color.WARNING
        elif ci == cm:
            color = Color.GREEN
        else:
            color = ''

        print(f"{color}{r['municipio']:<32} {ci:>5} {cm:>5} {co:>5} "
              f"{si:>8} {sm:>8} {un:>6}{Color.END} {pueblos_str}")

    print("─" * 100)
    print(f"{Color.BOLD}{'TOTALES':<32} {total_inpi:>5} {total_mun:>5} "
          f"{'':>5} {'':>8} {'':>8} {total_union:>6}{Color.END}")


def imprimir_detalle_municipio(resultado):
    """Imprime detalle completo de un municipio."""
    r = resultado
    subtitulo(f"{r['municipio']} — INPI:{r['inpi_total']} | Mun:{r['mun_total']} | Unión:{r['total_union']}")

    if r['pueblos']:
        pueblos_str = ", ".join(f"{k}: {v}" for k, v in r['pueblos'].items())
        print(f"  Pueblos indígenas: {Color.CYAN}{pueblos_str}{Color.END}")

    print(f"  Coinciden exactamente: {Color.GREEN}{r['coinciden']}{Color.END}")
    print(f"  Solo en INPI: {Color.WARNING}{r['solo_inpi']}{Color.END}")
    print(f"  Solo en Municipal: {Color.BLUE}{r['solo_mun']}{Color.END}")

    if r['variaciones']:
        print(f"\n  {Color.BOLD}⚠️  Posibles variaciones ortográficas:{Color.END}")
        for inpi_n, mun_n, sim in r['variaciones'][:15]:
            pct = int(sim * 100)
            print(f"    • INPI: \"{inpi_n}\" ↔ Mun: \"{mun_n}\"  ({pct}% similar)")

    # Comunidades solo en INPI
    real_solo_inpi = set(r['solo_inpi_lista'])
    matched_inpi = set(v[0] for v in r['variaciones'])
    verdaderas_solo_inpi = real_solo_inpi - matched_inpi

    if verdaderas_solo_inpi:
        print(f"\n  {Color.FAIL}❌ Comunidades solo en INPI (sin equivalente en Municipal):{Color.END}")
        for n in sorted(verdaderas_solo_inpi):
            print(f"    • {n}")

    # Localidades solo en Municipal
    real_solo_mun = set(r['solo_mun_lista'])
    matched_mun = set(v[1] for v in r['variaciones'])
    verdaderas_solo_mun = real_solo_mun - matched_mun

    if verdaderas_solo_mun:
        print(f"\n  {Color.BLUE}🆕 Localidades solo en Municipal (sin equivalente en INPI):{Color.END}")
        for n in sorted(verdaderas_solo_mun):
            print(f"    • {n}")


def estadisticas_pueblos(inpi_data):
    """Estadísticas globales por pueblo indígena."""
    titulo("ESTADÍSTICAS POR PUEBLO INDÍGENA")

    pueblo_stats = defaultdict(lambda: {'comunidades': 0, 'municipios': set()})
    for mun, coms in inpi_data.items():
        for c in coms:
            pueblo = c['pueblo']
            pueblo_stats[pueblo]['comunidades'] += 1
            pueblo_stats[pueblo]['municipios'].add(mun)

    for pueblo, stats in sorted(pueblo_stats.items(), key=lambda x: x[1]['comunidades'], reverse=True):
        n_coms = stats['comunidades']
        n_muns = len(stats['municipios'])
        pct = (n_coms / sum(len(v) for v in inpi_data.values())) * 100

        print(f"\n  {Color.BOLD}{Color.CYAN}{pueblo}{Color.END}")
        print(f"    Comunidades: {n_coms} ({pct:.1f}% del total)")
        print(f"    Municipios:  {n_muns}")
        print(f"    Presencia:   {', '.join(sorted(stats['municipios']))}")

        # Promedio de comunidades por municipio para este pueblo
        coms_por_mun = defaultdict(int)
        for mun, coms in inpi_data.items():
            count = sum(1 for c in coms if c['pueblo'] == pueblo)
            if count > 0:
                coms_por_mun[mun] = count

        top5 = sorted(coms_por_mun.items(), key=lambda x: x[1], reverse=True)[:5]
        print(f"    Top 5 municipios:")
        for mun, count in top5:
            print(f"      • {mun}: {count} comunidades")


def top_discrepancias(resultados):
    """Muestra los municipios con mayores diferencias."""
    titulo("TOP DISCREPANCIAS (INPI > Municipal)")

    sorted_by_diff = sorted(resultados, key=lambda x: x['inpi_total'] - x['mun_total'], reverse=True)

    print(f"{'#':<3} {'Municipio':<30} {'INPI':>5} {'Mun':>5} {'Faltantes':>9}")
    print("─" * 55)
    for i, r in enumerate(sorted_by_diff[:15], 1):
        diff = r['inpi_total'] - r['mun_total']
        if diff <= 0:
            break
        color = Color.FAIL if diff > 15 else (Color.WARNING if diff > 5 else '')
        print(f"{color}{i:<3} {r['municipio']:<30} {r['inpi_total']:>5} "
              f"{r['mun_total']:>5} {diff:>+9}{Color.END}")

    titulo("TOP DISCREPANCIAS (Municipal > INPI)")
    sorted_by_diff_inv = sorted(resultados, key=lambda x: x['mun_total'] - x['inpi_total'], reverse=True)

    print(f"{'#':<3} {'Municipio':<30} {'INPI':>5} {'Mun':>5} {'Extra Mun':>9}")
    print("─" * 55)
    for i, r in enumerate(sorted_by_diff_inv[:10], 1):
        diff = r['mun_total'] - r['inpi_total']
        if diff <= 0:
            break
        print(f"{Color.BLUE}{i:<3} {r['municipio']:<30} {r['inpi_total']:>5} "
              f"{r['mun_total']:>5} {diff:>+9}{Color.END}")


def exportar_unificado(resultados, inpi_data, mun_data, output_dir):
    """Exporta un CSV unificado con todas las comunidades de ambas fuentes."""
    os.makedirs(output_dir, exist_ok=True)

    # 1. CSV unificado por comunidad
    filepath = os.path.join(output_dir, "comunidades_unificadas.csv")
    with open(filepath, 'w', newline='', encoding='utf-8-sig') as f:
        writer = csv.writer(f)
        writer.writerow([
            'Municipio', 'Comunidad/Localidad', 'Pueblo_Indigena',
            'En_INPI', 'En_Municipal', 'Clave_Municipal', 'Observacion'
        ])

        for r in resultados:
            mun = r['municipio']
            inpi_coms = {c['comunidad'].lower().strip(): c for c in inpi_data.get(mun, [])}
            mun_locs = {l['localidad'].lower().strip(): l for l in mun_data.get(mun, [])}

            all_names = sorted(set(list(inpi_coms.keys()) + list(mun_locs.keys())))

            for name in all_names:
                en_inpi = name in inpi_coms
                en_mun = name in mun_locs

                display = inpi_coms[name]['comunidad'] if en_inpi else mun_locs[name]['localidad']
                pueblo = inpi_coms[name]['pueblo'] if en_inpi else ''
                clave = mun_locs[name]['clave'] if en_mun else ''

                if en_inpi and en_mun:
                    obs = 'Coincide en ambas fuentes'
                elif en_inpi:
                    obs = 'Solo en INPI'
                else:
                    obs = 'Solo en Municipal'

                writer.writerow([
                    mun, display, pueblo,
                    'Sí' if en_inpi else 'No',
                    'Sí' if en_mun else 'No',
                    clave, obs
                ])

    print(f"  ✅ {filepath}")

    # 2. CSV resumen por municipio
    filepath2 = os.path.join(output_dir, "resumen_municipios.csv")
    with open(filepath2, 'w', newline='', encoding='utf-8-sig') as f:
        writer = csv.writer(f)
        writer.writerow([
            'Municipio', 'INPI_Total', 'Municipal_Total', 'Coinciden',
            'Solo_INPI', 'Solo_Municipal', 'Total_Union',
            'Diferencia', 'Pueblos_Indigenas', 'Variaciones_Ortograficas'
        ])

        for r in resultados:
            pueblos_str = "; ".join(f"{k}({v})" for k, v in r['pueblos'].items()) if r['pueblos'] else ''
            writer.writerow([
                r['municipio'], r['inpi_total'], r['mun_total'],
                r['coinciden'], r['solo_inpi'], r['solo_mun'],
                r['total_union'], r['inpi_total'] - r['mun_total'],
                pueblos_str, len(r['variaciones'])
            ])

    print(f"  ✅ {filepath2}")

    # 3. CSV de variaciones ortográficas
    filepath3 = os.path.join(output_dir, "variaciones_ortograficas.csv")
    with open(filepath3, 'w', newline='', encoding='utf-8-sig') as f:
        writer = csv.writer(f)
        writer.writerow([
            'Municipio', 'Nombre_INPI', 'Nombre_Municipal', 'Similitud_%'
        ])

        for r in resultados:
            for inpi_n, mun_n, sim in r['variaciones']:
                writer.writerow([
                    r['municipio'], inpi_n, mun_n, f"{sim * 100:.1f}"
                ])

    print(f"  ✅ {filepath3}")

    # 4. CSV conteo real por municipio (el máximo considerando ambas fuentes)
    filepath4 = os.path.join(output_dir, "conteo_real_por_municipio.csv")
    with open(filepath4, 'w', newline='', encoding='utf-8-sig') as f:
        writer = csv.writer(f)
        writer.writerow([
            'Municipio', 'INPI', 'Municipal', 'Conteo_Real_Estimado',
            'Fuente_Principal', 'Pueblos_Indigenas'
        ])

        for r in resultados:
            # El conteo real estimado descuenta las variaciones ortográficas
            variaciones_count = len(r['variaciones'])
            conteo_real = r['total_union'] - variaciones_count
            fuente = 'INPI' if r['inpi_total'] >= r['mun_total'] else 'Municipal'
            pueblos_str = "; ".join(f"{k}" for k in r['pueblos'].keys()) if r['pueblos'] else 'No especificado'

            writer.writerow([
                r['municipio'], r['inpi_total'], r['mun_total'],
                conteo_real, fuente, pueblos_str
            ])

    print(f"  ✅ {filepath4}")


def indice_cobertura(resultados):
    """Calcula índice de cobertura municipal vs INPI."""
    titulo("ÍNDICE DE COBERTURA MUNICIPAL vs INPI")

    print(f"  {'Municipio':<32} {'Cobertura':>10} {'Barra'}")
    print("  " + "─" * 65)

    for r in sorted(resultados, key=lambda x: (x['coinciden'] / max(x['inpi_total'], 1)), reverse=True):
        if r['inpi_total'] == 0:
            continue
        cobertura = r['coinciden'] / r['inpi_total']
        barra_len = int(cobertura * 40)
        barra = "█" * barra_len + "░" * (40 - barra_len)

        if cobertura >= 0.7:
            color = Color.GREEN
        elif cobertura >= 0.4:
            color = Color.WARNING
        else:
            color = Color.FAIL

        print(f"  {r['municipio']:<32} {color}{cobertura:>9.1%}{Color.END} {color}{barra}{Color.END}")


# ═══════════════════════════════════════════════════════════════════
#                           MAIN
# ═══════════════════════════════════════════════════════════════════

def main():
    titulo("ANÁLISIS PROFUNDO: COMUNIDADES INDÍGENAS DE HIDALGO", "═")
    print("  Fuentes:")
    print(f"    📄 INPI: {INPI_FILE}")
    print(f"    📄 Municipal: {MUN_FILE}")

    # ─── Cargar datos ───
    subtitulo("Cargando datos...")
    inpi_data = leer_inpi(INPI_FILE)
    mun_data = leer_municipal(MUN_FILE)

    print(f"  INPI: {sum(len(v) for v in inpi_data.values())} comunidades en {len(inpi_data)} municipios")
    print(f"  Municipal: {sum(len(v) for v in mun_data.values())} localidades en {len(mun_data)} municipios")

    # ─── Análisis por municipio ───
    all_munis = sorted(set(list(inpi_data.keys()) + list(mun_data.keys())))
    resultados = []

    for mun in all_munis:
        inpi_coms = inpi_data.get(mun, [])
        mun_locs = mun_data.get(mun, [])
        if not inpi_coms and not mun_locs:
            continue
        resultado = analisis_municipio_detallado(mun, inpi_coms, mun_locs)
        resultados.append(resultado)

    # ─── Imprimir resultados ───
    imprimir_tabla_comparativa(resultados)
    top_discrepancias(resultados)
    indice_cobertura(resultados)
    estadisticas_pueblos(inpi_data)

    # ─── Detalle de los 10 municipios con mayor discrepancia ───
    titulo("DETALLE DE MUNICIPIOS CON MAYOR DISCREPANCIA")
    sorted_by_abs_diff = sorted(resultados, key=lambda x: abs(x['inpi_total'] - x['mun_total']), reverse=True)
    for r in sorted_by_abs_diff[:10]:
        if abs(r['inpi_total'] - r['mun_total']) > 2:
            imprimir_detalle_municipio(r)

    # ─── Exportar CSVs ───
    titulo("EXPORTANDO RESULTADOS")
    exportar_unificado(resultados, inpi_data, mun_data, OUTPUT_DIR)

    # ─── Resumen final ───
    titulo("RESUMEN FINAL")
    total_union_all = sum(r['total_union'] for r in resultados)
    total_variaciones = sum(len(r['variaciones']) for r in resultados)
    total_real_estimado = total_union_all - total_variaciones

    print(f"  📊 Total comunidades INPI:                {sum(r['inpi_total'] for r in resultados):,}")
    print(f"  📊 Total localidades Municipal:            {sum(r['mun_total'] for r in resultados):,}")
    print(f"  📊 Total unión (sin desduplicar ortografía): {total_union_all:,}")
    print(f"  📊 Variaciones ortográficas detectadas:    {total_variaciones}")
    print(f"  📊 {Color.BOLD}{Color.GREEN}TOTAL REAL ESTIMADO:                     {total_real_estimado:,}{Color.END}")
    print()
    print(f"  📁 Resultados exportados en: {OUTPUT_DIR}/")
    print(f"     • comunidades_unificadas.csv")
    print(f"     • resumen_municipios.csv")
    print(f"     • variaciones_ortograficas.csv")
    print(f"     • conteo_real_por_municipio.csv")
    print()


if __name__ == "__main__":
    main()
