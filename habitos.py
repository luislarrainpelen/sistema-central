"""Cálculos del módulo Hábitos (Fase 2). Solo lee: no escribe archivos.

Un hábito se marca con una línea "- [x] DD/MM/AAAA" bajo el título
"## Registro", al final de su nota. Una casilla vacía "- [ ]" no cuenta.
Seguimiento: semanal (lunes a domingo) para los hábitos N/semana y mensual
para los diarios. El inicio de un hábito es la primera fecha de su registro.
Meta de días (meta_dias, opcional): total de días marcados, aunque no sean seguidos.
Cumplir una meta no impide seguir marcando.
"""
import calendar
import re
from datetime import date, datetime, timedelta

import lector

TITULO_REGISTRO = "## Registro"
# "- [x] 21/12/2026" (también acepta X mayúscula y espacios de más)
PATRON_MARCADA = re.compile(r"^\s*[-*]\s+\[[xX]\]\s+(\d{2}/\d{2}/\d{4})\s*$")
PATRON_SEMANA = re.compile(r"^(\d)/semana$")
FRECUENCIAS = ["diaria"] + [f"{n}/semana" for n in range(1, 7)]
DIAS = ["Lun", "Mar", "Mié", "Jue", "Vie", "Sáb", "Dom"]


# ---------- Lectura ----------

def lineas_seccion(cuerpo, titulo):
    # Devuelve las líneas bajo un título "## ...", hasta el siguiente título # o ##
    dentro, lineas = False, []
    for linea in cuerpo.splitlines():
        if linea.strip() == titulo:
            dentro = True
            continue
        if dentro and (linea.startswith("# ") or linea.startswith("## ")):
            break
        if dentro:
            lineas.append(linea)
    return lineas


def texto_seccion(cuerpo, titulo):
    # Texto de una sección, sin líneas vacías al inicio ni al final
    return "\n".join(lineas_seccion(cuerpo, titulo)).strip()


def fechas_marcadas(cuerpo):
    # Fechas de las casillas marcadas en ## Registro. Ignora fechas imposibles (31/02).
    fechas = set()
    for linea in lineas_seccion(cuerpo, TITULO_REGISTRO):
        coincidencia = PATRON_MARCADA.match(linea)
        if not coincidencia:
            continue
        try:
            fechas.add(datetime.strptime(coincidencia.group(1), "%d/%m/%Y").date())
        except ValueError:
            pass
    return fechas


def titulo(cuerpo):
    # Primer título "# ..." de la nota (lleva tildes, a diferencia del nombre del archivo)
    for linea in cuerpo.splitlines():
        if linea.startswith("# "):
            return linea[2:].strip()
    return None


def meta_semanal(frecuencia):
    # "diaria" -> 7 veces por semana; "3/semana" -> 3; otro valor -> None
    if frecuencia == "diaria":
        return 7
    coincidencia = PATRON_SEMANA.match(str(frecuencia or "").strip())
    if coincidencia and 1 <= int(coincidencia.group(1)) <= 7:
        return int(coincidencia.group(1))
    return None


def es_meta_dias(valor):
    # True si es un número entero mayor que 0 (en Python, True también es int: se descarta)
    return isinstance(valor, int) and not isinstance(valor, bool) and valor > 0


def leer_habitos(notas):
    # Filtra las notas con tipo: habito y arma un resumen de cada una
    habitos = []
    for nota in notas:
        p = nota["propiedades"]
        if p.get("tipo") != "habito":
            continue
        meta = meta_semanal(p.get("frecuencia"))
        avisos = [] if meta else [f"frecuencia no reconocida: {p.get('frecuencia')!r}. Usa diaria o N/semana."]
        meta_dias = p.get("meta_dias")
        if meta_dias is not None and not es_meta_dias(meta_dias):
            avisos.append(f"meta_dias no reconocida: {meta_dias!r}. Usa un número entero mayor que 0.")
            meta_dias = None
        habitos.append({
            "nombre": titulo(nota["cuerpo"]) or nota["nombre"],
            "ruta": nota["ruta"],
            "frecuencia": p.get("frecuencia"),
            "area": lector.limpiar_enlace(p.get("area")),
            "meta": meta,
            "meta_dias": meta_dias,
            "fechas": fechas_marcadas(nota["cuerpo"]),
            "definicion": texto_seccion(nota["cuerpo"], "## Qué cuenta como cumplido"),
            "notas": texto_seccion(nota["cuerpo"], "## Notas"),
            "avisos": avisos,
        })
    return sorted(habitos, key=lambda h: h["nombre"].lower())


def areas_disponibles(notas):
    # Nombres de las notas con tipo: area, para elegir el área de un hábito
    return sorted(n["nombre"] for n in notas if n["propiedades"].get("tipo") == "area")


# ---------- Avance ----------

def lunes(fecha):
    # Lunes de la semana de una fecha (semanas de lunes a domingo)
    return fecha - timedelta(days=fecha.weekday())


def porcentaje(realizados, esperados):
    # Porcentaje entero entre 0 y 100; sin nada esperado, 0
    return min(100, round(realizados / esperados * 100)) if esperados else 0


def avance_semana(fechas, meta, hoy):
    # (realizados, esperados) en la semana de hoy, de lunes a domingo
    inicio = lunes(hoy)
    realizados = sum(1 for f in fechas if inicio <= f <= inicio + timedelta(days=6))
    return realizados, meta


def avance_mes(fechas, anio, mes, hoy):
    # (realizados, esperados) de un hábito diario en un mes.
    # Esperados = días desde su inicio (primera fecha marcada) hasta hoy o fin de mes.
    primero = date(anio, mes, 1)
    ultimo = date(anio, mes, calendar.monthrange(anio, mes)[1])
    inicio = max(primero, min(fechas) if fechas else hoy)
    fin = min(ultimo, hoy)
    esperados = max(0, (fin - inicio).days + 1)
    realizados = sum(1 for f in fechas if primero <= f <= fin)
    return realizados, esperados


# ---------- Rachas ----------

def rachas_diarias(fechas, hoy):
    # Racha actual: días seguidos hasta hoy (o hasta ayer si hoy aún no está marcado)
    dia = hoy if hoy in fechas else hoy - timedelta(days=1)
    actual = 0
    while dia in fechas:
        actual += 1
        dia -= timedelta(days=1)
    # Racha máxima: la serie más larga de días seguidos en todo el registro
    maxima, serie, anterior = 0, 0, None
    for f in sorted(fechas):
        serie = serie + 1 if anterior and f - anterior == timedelta(days=1) else 1
        maxima = max(maxima, serie)
        anterior = f
    return actual, maxima


def rachas_semanales(fechas, meta, hoy):
    # Semanas seguidas que cumplieron la meta. La semana en curso suma solo si ya la cumplió.
    por_semana = {}
    for f in fechas:
        por_semana[lunes(f)] = por_semana.get(lunes(f), 0) + 1
    cumplidas = {semana for semana, veces in por_semana.items() if veces >= meta}
    semana = lunes(hoy) if lunes(hoy) in cumplidas else lunes(hoy) - timedelta(weeks=1)
    actual = 0
    while semana in cumplidas:
        actual += 1
        semana -= timedelta(weeks=1)
    maxima, serie, anterior = 0, 0, None
    for s in sorted(cumplidas):
        serie = serie + 1 if anterior and s - anterior == timedelta(weeks=1) else 1
        maxima = max(maxima, serie)
        anterior = s
    return actual, maxima


# ---------- Resúmenes para la página ----------

def resumen(habitos, hoy=None):
    # Una fila por hábito válido: semanal para N/semana, mensual para diarios
    hoy = hoy or date.today()
    filas = []
    for h in habitos:
        if not h["meta"]:
            continue  # frecuencia no reconocida: se avisa aparte
        if h["meta"] == 7:
            realizados, esperados = avance_mes(h["fechas"], hoy.year, hoy.month, hoy)
            actual, maxima = rachas_diarias(h["fechas"], hoy)
            periodo, unidad = "mes", "días"
        else:
            realizados, esperados = avance_semana(h["fechas"], h["meta"], hoy)
            actual, maxima = rachas_semanales(h["fechas"], h["meta"], hoy)
            periodo, unidad = "semana", "semanas"
        # Meta cumplida: la de la semana o la de días. Se puede seguir marcando.
        semana_cumplida = periodo == "semana" and realizados >= esperados
        dias_cumplidos = bool(h["meta_dias"]) and len(h["fechas"]) >= h["meta_dias"]
        filas.append({
            "habito": h, "periodo": periodo, "unidad": unidad,
            "meta_cumplida": semana_cumplida or dias_cumplidos,
            "realizados": realizados, "esperados": esperados,
            "porcentaje": porcentaje(realizados, esperados),
            "racha_actual": actual, "racha_maxima": maxima,
        })
    return filas


def cumplimiento_total(filas, periodo):
    # Cumplimiento conjunto de los hábitos de un periodo ("semana" o "mes").
    # Lo que pasa de la meta no compensa a otro hábito. None si no hay hábitos.
    del_periodo = [f for f in filas if f["periodo"] == periodo]
    if not del_periodo:
        return None
    esperados = sum(f["esperados"] for f in del_periodo)
    realizados = sum(min(f["realizados"], f["esperados"]) for f in del_periodo)
    return porcentaje(realizados, esperados)


def datos_semana(habitos, hoy=None):
    # Una fila por día de la semana de hoy: cuántos hábitos se cumplieron.
    # Los días futuros quedan sin valor (la línea se corta).
    hoy = hoy or date.today()
    filas = []
    for i in range(7):
        dia = lunes(hoy) + timedelta(days=i)
        cumplidos = sum(1 for h in habitos if dia in h["fechas"])
        filas.append({
            "orden": i,
            "Día": f"{DIAS[i]} {dia:%d/%m}",
            "Hábitos cumplidos": cumplidos if dia <= hoy else None,
        })
    return filas


def datos_mes(habitos, anio, mes):
    # Dos listas para el calendario: los días del mes (con su posición en la
    # cuadrícula) y los cumplimientos (un registro por hábito y día).
    dias, marcas = [], []
    primer_lunes = lunes(date(anio, mes, 1))
    for numero in range(1, calendar.monthrange(anio, mes)[1] + 1):
        dia = date(anio, mes, numero)
        posicion = {"Día": DIAS[dia.weekday()], "Semana": (lunes(dia) - primer_lunes).days // 7}
        dias.append({**posicion, "Número": numero})
        for h in habitos:
            if dia in h["fechas"]:
                marcas.append({**posicion, "Hábito": h["nombre"], "Fecha": f"{dia:%d/%m/%Y}"})
    return dias, marcas
