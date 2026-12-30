"""Centro de control: páginas Hoy, Proyectos, Hábitos, Listas y Notas.

Layout: multipágina con st.navigation (barra lateral), cada página en centered.
Las páginas son funciones de este archivo. Lee la bóveda en cada recarga (sin caché)
y solo escribe por medio de escritor.py (hábitos, listas y notas).
El botón «Crear nota» está bajo las páginas y solo aparece en el PC.
Abrir (desde la carpeta codigo):
    ..\\.venv\\Scripts\\python.exe -m streamlit run app.py

Versión web (Streamlit Community Cloud): se activa si los Secrets tienen la sección
[web]. Pide entrar con Google, lee las notas desde Drive y
solo permite marcar hábitos hoy o ayer, y marcar, desmarcar y agregar en Listas.
Las notas solo se ven.
"""
import re
import tomllib
from datetime import date, datetime, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from zoneinfo import ZoneInfo

import altair as alt
import pandas as pd
import streamlit as st
from google.auth.exceptions import GoogleAuthError

import drive
import escritor
import google_lectura
import habitos
import lector
import listas
import navegador
import plantillas
import ui

MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio",
         "agosto", "septiembre", "octubre", "noviembre", "diciembre"]
DIAS_SEMANA = ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado", "Domingo"]
SIN_AREA = "Sin área"
GOOGLE_TASKS = "Google Tasks"  # botón de Listas y nombre en los avisos
MAX_AGENDA = 5  # elementos a la vista; el resto queda en «Ver más»
# Solo abren cada sitio: la app no les envía datos ni usa IA
ENLACES_AGENDA = {"Calendar": "https://calendar.google.com", "Tasks": "https://tasks.google.com",
                  "Gemini": "https://gemini.google.com", "Claude": "https://claude.ai"}


# ---------- Versión web ----------

def es_web():
    # True solo si hay Secrets con la sección [web]; en el PC no existen
    try:
        return "web" in st.secrets
    except FileNotFoundError:
        return False


ES_WEB = es_web()


def leer_zona():
    # Zona horaria de la versión web, porque su servidor puede estar en otro país.
    # Sale de [web] zona en los Secrets. En el PC devuelve None: se usa la hora del equipo.
    if not ES_WEB:
        return None
    try:
        return ZoneInfo(st.secrets["web"]["zona"])
    except (KeyError, ValueError, TypeError, OSError):  # falta la clave o no es una zona válida
        ui.setup_page("Falta la zona horaria")
        st.error('Revisa la zona horaria: en los Secrets, sección [web], escribe por ejemplo zona = "America/Santiago".',
                 icon=":material/schedule:")
        st.stop()


ZONA = leer_zona()


def exigir_login():
    # Detiene la app si no entró la cuenta de Google autorizada
    if not st.user.is_logged_in:
        ui.setup_page("Entrar")
        st.title("Centro de control")
        st.button("Entrar con Google", type="primary", icon=":material/login:", on_click=st.login)
        st.stop()
    if st.user.get("email") != st.secrets["web"]["correo"] or not st.user.get("email_verified"):
        ui.setup_page("Sin acceso")
        st.error("Esta cuenta no tiene acceso.", icon=":material/lock:")
        st.button("Salir", icon=":material/logout:", on_click=st.logout)
        st.stop()


@st.cache_data(ttl=300, max_entries=1, show_spinner="Leyendo las notas de Drive…")
def leer_drive(carpetas_datos):
    # Descarga a una carpeta temporal, lee las notas y borra la carpeta. Se repite cada 5 minutos.
    with TemporaryDirectory() as temporal:
        boveda = Path(temporal)
        ids, faltan = drive.descargar(dict(st.secrets["cuenta_servicio"]), carpetas_datos, boveda)
        notas, errores, conflictos = lector.leer_boveda(boveda, carpetas_datos)
    errores += [(boveda / nombre, "carpeta no compartida en Drive") for nombre in faltan]
    return ids, boveda, notas, errores, conflictos


def cargar_datos_web():
    # Igual que cargar_datos, pero desde Drive. Sin la clave escritura, solo se puede ver.
    web = st.secrets["web"]
    datos, escritura = list(web["datos"]), list(web.get("escritura", []))
    ids, *resto = leer_drive(datos)
    return {"carpetas": {"datos": datos, "escritura": escritura}, "ids": ids}, *resto


def marcar_en_drive(habito, fecha, boveda, carpetas_escritura):
    # Marca el hábito en Drive y olvida las notas leídas, para volver a bajarlas
    escritor.revisar_fecha(fecha, fecha_hoy())
    escritor.revisar_permiso(habito["ruta"], boveda, carpetas_escritura)
    return modificar_en_drive(habito["id_drive"],
                              lambda texto: escritor.agregar_al_registro(texto, f"{fecha:%d/%m/%Y}"))


def modificar_en_drive(id_nota, cambiar):
    # Olvida las notas leídas aunque falle, para mostrar la versión actual
    try:
        return drive.modificar(dict(st.secrets["cuenta_servicio"]), id_nota, cambiar)
    finally:
        leer_drive.clear()


def olvidar_lecturas():
    # Botón Actualizar: vuelve a leer las notas de Drive, Calendar y Tasks
    leer_drive.clear()
    leer_eventos.clear()
    leer_tareas.clear()


def fecha_hoy():
    return ahora().date()


def ahora():
    # Fecha y hora con su zona
    return datetime.now(ZONA).astimezone(ZONA)


def mostrar_botones_web():
    with st.sidebar:
        st.button("Actualizar", icon=":material/refresh:", on_click=olvidar_lecturas)
        st.button("Salir", icon=":material/logout:", on_click=st.logout)


# ---------- Comunes a las páginas ----------

def cargar_datos():
    # Lee config.toml y la bóveda en cada recarga (sin caché: así se ven los cambios de Obsidian)
    config = lector.cargar_config()
    boveda = Path(config["rutas"]["boveda"])
    if not boveda.is_dir():
        raise FileNotFoundError(f"no encuentro la bóveda en {boveda}")
    notas, errores, conflictos = lector.leer_boveda(boveda, config["carpetas"]["datos"])
    return config, boveda, notas, errores, conflictos


def cargar_o_detener():
    # Igual que cargar_datos, pero muestra un error y detiene la página si falla
    if ES_WEB:
        try:
            return cargar_datos_web()
        except (OSError, GoogleAuthError, ValueError, KeyError) as error:
            print(f"Error al leer Drive: {error!r}")  # detalle solo en el registro de Streamlit Cloud
            st.error("No pude leer las notas de Drive. Revisa los Secrets y los permisos.",
                     icon=":material/error:")
            st.stop()
    try:
        return cargar_datos()
    except (SystemExit, FileNotFoundError, KeyError) as error:
        st.error(f"No pude leer la bóveda ({error}). Revisa config.toml.", icon=":material/error:")
        st.stop()


def leer_lista_habitos(config, notas):
    # Hábitos de la bóveda, cada uno con el id de su nota en Drive (solo existe en la web)
    lista = habitos.leer_habitos(notas)
    for h in lista:
        h["id_drive"] = config.get("ids", {}).get(h["ruta"])
    return lista


def mostrar_avisos_config(carpetas_escritura):
    # En el PC, avisa si la app no puede escribir (en la web puede ser a propósito: solo ver)
    if not carpetas_escritura and not ES_WEB:
        st.warning("Falta la clave escritura en [carpetas] de config.toml. Sin ella la app no escribe.",
                   icon=":material/warning:")


def mostrar_avisos_habitos(lista):
    # Hábitos con una frecuencia o una meta de días que la app no reconoce
    for h in lista:
        for aviso in h["avisos"]:
            st.warning(f"{h['nombre']}: {aviso}", icon=":material/warning:")


def mostrar_problemas(boveda, errores, conflictos):
    # Notas que el lector saltó: errores de formato y conflictos de Syncthing
    total = len(errores) + len(conflictos)
    if total == 0:
        return
    with st.expander(f"Notas por revisar ({total})", icon=":material/error:"):
        for ruta, mensaje in errores:
            st.text(f"Error · {ruta.relative_to(boveda)}: {mensaje}")
        for ruta in conflictos:
            st.text(f"Conflicto de Syncthing · {ruta.relative_to(boveda)}")


# ---------- Google Calendar y Tasks ----------

def acceso_google(config):
    # Autorización de Google: en la web, en los Secrets; en el PC, en el archivo que indica config.toml.
    # Devuelve None si no está configurada.
    if ES_WEB:
        return dict(st.secrets["google"]) if "google" in st.secrets else None
    ruta = config.get("google", {}).get("acceso")
    return tomllib.loads(Path(ruta).read_text(encoding="utf-8"))["google"] if ruta else None


# Se vuelven a leer cada 5 minutos. El guion bajo evita usar la clave para identificar lo guardado.
@st.cache_data(ttl=300, max_entries=1, show_spinner="Leyendo Google Calendar…")
def leer_eventos(_acceso, hoy):
    return google_lectura.leer_eventos(google_lectura.conectar(_acceso), hoy, ZONA)


@st.cache_data(ttl=300, max_entries=1, show_spinner="Leyendo Google Tasks…")
def leer_tareas(_acceso):
    return google_lectura.leer_tareas(google_lectura.conectar(_acceso))


def leer_google(nombre, leer, *datos):
    # Lo leído, o None si Google no responde
    try:
        return leer(*datos)
    except (OSError, GoogleAuthError, ValueError, KeyError) as error:
        print(f"Error al leer {nombre}: {type(error).__name__}")  # sin detalle: podría incluir datos personales
        return None


def avisar_si_falta(nombre, leido):
    # Aviso corto si leer_google no pudo leer
    if leido is None:
        st.warning(f"No pude leer {nombre}.", icon=":material/warning:")


def con_atrasada(titulo, atrasada):
    # Título de una tarea o un evento, con su etiqueta si está atrasada
    return ui.texto_literal(titulo) + (" :red-badge[Atrasada]" if atrasada else "")


# ---------- Página Hoy ----------

def mostrar_agenda(config):
    # Eventos y tareas de hoy. Si falla Google, el resto de la página sigue igual.
    try:
        acceso = acceso_google(config)
    except (OSError, ValueError, KeyError):
        st.warning("No pude abrir el archivo de acceso a Google. Revisa la ruta en config.toml.",
                   icon=":material/warning:")
        return
    if not acceso:
        st.info("Para ver tus eventos y tareas, falta conectar Google. Los pasos están en docs/google.md.",
                icon=":material/info:")
        return
    momento = ahora()
    eventos = leer_google("Google Calendar", leer_eventos, acceso, momento.date())
    tareas = leer_google(GOOGLE_TASKS, leer_tareas, acceso)
    avisar_si_falta("Google Calendar", eventos)
    avisar_si_falta(GOOGLE_TASKS, tareas)
    agenda = google_lectura.armar_agenda(eventos or [], tareas or [], momento)
    if not agenda and eventos is not None and tareas is not None:
        st.text("Nada agendado para hoy.")
    mostrar_filas_agenda(agenda[:MAX_AGENDA])
    if len(agenda) > MAX_AGENDA:
        with st.expander(f"Ver más ({len(agenda) - MAX_AGENDA})"):
            mostrar_filas_agenda(agenda[MAX_AGENDA:])


def mostrar_filas_agenda(filas):
    # Hora (o «Todo el día» o «Tarea») a la izquierda y título a la derecha
    with st.container(gap="xsmall"):
        for f in filas:
            with st.container(horizontal=True, vertical_alignment="center"):
                st.caption(f["cuando"], width=80)
                with st.container(width="stretch"):  # así un título largo no baja de la hora
                    st.markdown(con_atrasada(f["titulo"], f["atrasada"]))


def mostrar_enlaces_agenda():
    with st.container(horizontal=True):
        for nombre, direccion in ENLACES_AGENDA.items():
            st.link_button(nombre, direccion, icon=":material/open_in_new:", type="tertiary")


def marcar_hoy(habito, boveda, carpetas_escritura):
    # Calcula la fecha al pulsar: la página pudo quedar abierta desde ayer
    marcar(habito, fecha_hoy(), boveda, carpetas_escritura)


def orden_hoy(fila, hoy):
    # 0 = pendiente, 1 = marcado hoy, 2 = sin marcar hoy, con su meta (semanal o de días) cumplida
    if hoy in fila["habito"]["fechas"]:
        return 1
    return 2 if fila["meta_cumplida"] else 0


def texto_meta_dias(habito):
    # "37 de 100 días" o "104 de 100 días · meta cumplida"; vacío si no tiene meta de días
    if not habito["meta_dias"]:
        return ""
    total = len(habito["fechas"])
    cumplida = " · meta cumplida" if total >= habito["meta_dias"] else ""
    return f"{total} de {texto_racha(habito['meta_dias'], 'días')}{cumplida}"


def texto_avance(fila):
    # "Diaria · racha de 5 días" o "1 de 3 esta semana", más la meta de días si tiene
    if fila["periodo"] == "semana":
        avance = f"{fila['realizados']} de {fila['esperados']} esta semana"
    else:
        avance = f"Diaria · racha de {texto_racha(fila['racha_actual'], fila['unidad'])}"
    meta_dias = texto_meta_dias(fila["habito"])
    return f"{avance} · {meta_dias}" if meta_dias else avance


def mostrar_habitos_hoy(lista, boveda, carpetas_escritura, hoy):
    # Pendientes arriba y cumplidos debajo, con un solo botón por hábito.
    # Solo se bloquea lo ya marcado hoy: con la meta cumplida se puede seguir marcando.
    filas = sorted(habitos.resumen(lista, hoy), key=lambda f: orden_hoy(f, hoy))
    pendientes = sum(1 for f in filas if orden_hoy(f, hoy) == 0)
    if filas:
        st.caption("Todo listo por hoy" if pendientes == 0
                   else f"{'Queda' if pendientes == 1 else 'Quedan'} {pendientes} por marcar")
    for f in filas:
        h, marcado = f["habito"], hoy in f["habito"]["fechas"]
        with st.container(horizontal=True, vertical_alignment="center"):
            with st.container(gap=None, width="stretch"):
                st.text(h["nombre"])
                st.caption(texto_avance(f))
            st.button(
                "Cumplido" if marcado else "Marcar",
                key=f"hoy_{h['ruta']}",
                icon=":material/check:" if marcado else ":material/add:",
                disabled=marcado or not carpetas_escritura,
                on_click=marcar_hoy,
                args=(h, boveda, carpetas_escritura),
            )


def etiqueta_vence(faltan):
    # (texto, color) de la etiqueta de un proyecto que vence
    dias = "1 día" if abs(faltan) == 1 else f"{abs(faltan)} días"
    if faltan < 0:
        return f"Atrasado {dias}", "red"
    return ("Vence hoy", "orange") if faltan == 0 else (f"Vence en {dias}", "gray")


def mostrar_vencen(proyectos, hoy):
    vencen, invalidos = lector.proyectos_que_vencen(proyectos, hoy)
    if not vencen:
        with st.container(horizontal=True, vertical_alignment="center"):
            st.text("Nada vence en los próximos 7 días.", width="content")
            st.page_link(PAGINA_PROYECTOS, label="Ver proyectos")
    for p in vencen:
        texto, color = etiqueta_vence(p["faltan"])
        paso = f"Próximo paso: {p['proximo_paso']}" if p["proximo_paso"] else "Sin próximo paso"
        with st.container(gap=None):
            with st.container(horizontal=True, vertical_alignment="center"):
                st.markdown(f"**{ui.texto_literal(p['nombre'])}**", width="content")
                st.badge(texto, color=color)
            st.caption(ui.texto_literal(f"{lector.fecha_texto(p['vence'])} · {paso}"))
    for p in invalidos:
        st.warning(ui.texto_literal(f"{p['nombre']}: vence no es una fecha válida ({p['vence']}). Usa AAAA-MM-DD."),
                   icon=":material/warning:")


def pagina_hoy():
    ui.setup_page("Hoy")
    hoy = fecha_hoy()
    st.title("Hoy")
    st.caption(f"{DIAS_SEMANA[hoy.weekday()]} {hoy:%d/%m/%Y}")
    mostrar_aviso()
    config, boveda, notas, errores, conflictos = cargar_o_detener()
    carpetas_escritura = config["carpetas"].get("escritura", [])
    lista = leer_lista_habitos(config, notas)

    st.subheader("Agenda")
    mostrar_agenda(config)
    mostrar_enlaces_agenda()

    st.subheader("Proyectos que vencen")
    mostrar_vencen(lector.proyectos_activos(notas), hoy)

    st.subheader("Hábitos")
    mostrar_avisos_config(carpetas_escritura)
    if not lista:
        st.info("No hay hábitos." + ("" if ES_WEB else " Crea el primero en la página Hábitos."),
                icon=":material/info:")
    mostrar_habitos_hoy(lista, boveda, carpetas_escritura, hoy)
    mostrar_avisos_habitos(lista)

    mostrar_problemas(boveda, errores, conflictos)


# ---------- Página Proyectos ----------

def filas_proyectos(proyectos):
    # Una fila por proyecto, con nombres de columna en español y fechas DD/MM/AAAA
    return [
        {
            "Proyecto": p["nombre"],
            "Área": p["area"] or "",
            "Próximo paso": p["proximo_paso"] or "",
            "Actualizado": lector.fecha_texto(p["actualizado"]),
            "Vence": lector.fecha_texto(p["vence"]),
        }
        for p in proyectos
    ]


def pagina_proyectos():
    ui.setup_page("Proyectos")
    st.title("Proyectos")
    _, boveda, notas, errores, conflictos = cargar_o_detener()
    proyectos = lector.proyectos_activos(notas)
    if not proyectos:
        st.info("No hay proyectos activos." + ("" if ES_WEB else " Crea uno con Crear nota."),
                icon=":material/info:")
    else:
        cantidad = len(proyectos)
        st.caption(f"{cantidad} proyecto activo" if cantidad == 1 else f"{cantidad} proyectos activos")
        st.dataframe(filas_proyectos(proyectos), hide_index=True)
        for p in proyectos:
            for aviso in p["avisos"]:
                st.warning(f"{p['nombre']}: {aviso}", icon=":material/warning:")
    mostrar_problemas(boveda, errores, conflictos)


# ---------- Página Hábitos: textos ----------

def ultimos_meses(hoy, cantidad=12):
    # [(año, mes), ...] desde el mes actual hacia atrás
    anio, mes, meses = hoy.year, hoy.month, []
    for _ in range(cantidad):
        meses.append((anio, mes))
        anio, mes = (anio - 1, 12) if mes == 1 else (anio, mes - 1)
    return meses


def texto_mes(anio_mes):
    return f"{MESES[anio_mes[1] - 1].capitalize()} {anio_mes[0]}"


def texto_frecuencia(frecuencia):
    # "diaria" -> "Diaria"; "3/semana" -> "3 por semana"
    texto = str(frecuencia)
    return "Diaria" if texto == "diaria" else texto.replace("/semana", " por semana")


def texto_racha(cantidad, unidad):
    # 1 día, 5 días, 1 semana, 2 semanas
    singular = {"días": "día", "semanas": "semana"}[unidad]
    return f"{cantidad} {singular if cantidad == 1 else unidad}"


def avisar(tipo, texto):
    # Guarda un aviso para mostrarlo después de recargar la página
    st.session_state.aviso = (tipo, texto)


def mostrar_aviso():
    # Muestra (una sola vez) el resultado de la última acción
    aviso = st.session_state.pop("aviso", None)
    if not aviso:
        return
    tipo, texto = aviso
    if tipo == "ok":
        st.toast(texto, icon=":material/check_circle:")
    elif tipo == "creada":
        st.success(texto, icon=":material/check:")
    else:
        st.error(texto, icon=":material/error:")


# ---------- Página Hábitos: resumen y gráficos ----------

def mostrar_resumen(filas):
    # Dos métricas: cumplimiento semanal (hábitos N/semana) y mensual (diarios)
    semana = habitos.cumplimiento_total(filas, "semana")
    mes = habitos.cumplimiento_total(filas, "mes")
    with st.container(horizontal=True):
        st.metric("Esta semana", "—" if semana is None else f"{semana} %", border=True,
                  help="Hábitos semanales: veces realizadas sobre la meta de cada uno, de lunes a domingo.")
        st.metric("Este mes", "—" if mes is None else f"{mes} %", border=True,
                  help="Hábitos diarios: días cumplidos sobre los días desde su inicio (primera fecha marcada).")


def grafico_semana(lista, hoy):
    # Línea con los hábitos cumplidos cada día de esta semana
    datos = pd.DataFrame(habitos.datos_semana(lista, hoy))
    orden = list(datos["Día"])
    return alt.Chart(datos).mark_line(point=True).encode(
        x=alt.X("Día:N", sort=orden, title=None, axis=alt.Axis(labelAngle=0)),
        y=alt.Y("Hábitos cumplidos:Q", title="Hábitos cumplidos",
                scale=alt.Scale(domain=[0, max(1, len(lista))]),
                axis=alt.Axis(tickMinStep=1, format="d")),
        tooltip=["Día", "Hábitos cumplidos"],
    ).properties(height=260)


def circulo_hoy(dias, x, y):
    # Círculo alrededor del número de hoy. currentColor = color del texto de la app:
    # claro en modo oscuro y oscuro en modo claro, también al cambiar de tema
    return alt.Chart(dias).mark_point(
        shape="circle", size=380, filled=False, stroke="currentColor", strokeWidth=1.5, opacity=1, yOffset=-12,
    ).encode(x=x, y=y)


def grafico_mes(lista, anio, mes, hoy):
    # Calendario del mes (lunes a domingo) con un punto de color por hábito cumplido
    dias, marcas = habitos.datos_mes(lista, anio, mes)
    dias = pd.DataFrame(dias)
    marcas = pd.DataFrame(marcas, columns=["Día", "Semana", "Hábito", "Fecha"])
    x = alt.X("Día:N", sort=habitos.DIAS, title=None,
              scale=alt.Scale(paddingInner=0.08), axis=alt.Axis(orient="top", labelAngle=0, ticks=False, domain=False))
    y = alt.Y("Semana:O", axis=None, scale=alt.Scale(paddingInner=0.08))
    celdas = alt.Chart(dias).mark_rect(opacity=0.08, cornerRadius=6).encode(x=x, y=y)
    numeros = alt.Chart(dias).mark_text(dy=-12, fontSize=11, opacity=0.7, color="currentColor").encode(x=x, y=y, text="Número:Q")
    # Una capa por hábito, cada una corrida unos píxeles para que los puntos no se tapen
    nombres = [h["nombre"] for h in lista]
    color = alt.Color("Hábito:N", scale=alt.Scale(domain=nombres), legend=alt.Legend(orient="bottom", title=None))
    capas = [celdas, numeros]
    if (hoy.year, hoy.month) == (anio, mes):
        capas.append(circulo_hoy(dias[dias["Número"] == hoy.day], x, y))
    for i, nombre in enumerate(nombres):
        desplazamiento = (i - (len(nombres) - 1) / 2) * 13
        capas.append(alt.Chart(marcas[marcas["Hábito"] == nombre]).mark_circle(
            size=80, opacity=1, xOffset=desplazamiento, yOffset=8,
        ).encode(x=x, y=y, color=color, tooltip=["Hábito", "Fecha"]))
    return alt.layer(*capas).properties(height=330)


def mostrar_graficos(lista, hoy):
    # Selector Semana | Mes y el gráfico correspondiente
    vista = st.segmented_control("Vista", ["Semana", "Mes"], default="Semana", required=True,
                                 label_visibility="collapsed")
    if vista == "Semana":
        st.caption(f"Hábitos cumplidos por día, semana del {habitos.lunes(hoy):%d/%m/%Y}")
        st.altair_chart(grafico_semana(lista, hoy), alt="Hábitos cumplidos cada día de esta semana")
        return
    anio, mes = st.selectbox("Mes", ultimos_meses(hoy), format_func=texto_mes)
    st.caption("Días en que se cumplió cada hábito")
    st.altair_chart(grafico_mes(lista, anio, mes, hoy), alt=f"Calendario de hábitos de {texto_mes((anio, mes))}")


# ---------- Página Hábitos: detalle ----------

def filas_detalle(filas):
    # Una fila por hábito: semanales con la semana en curso, diarios con el mes
    return [
        {
            "Hábito": f["habito"]["nombre"],
            "Frecuencia": texto_frecuencia(f["habito"]["frecuencia"]),
            "Periodo": "Esta semana" if f["periodo"] == "semana" else "Este mes",
            "Realizado": f"{f['realizados']} de {f['esperados']}",
            "Cumplimiento": f["porcentaje"],
            "Meta de días": texto_meta_dias(f["habito"]),
            "Racha actual": texto_racha(f["racha_actual"], f["unidad"]),
            "Racha máxima": texto_racha(f["racha_maxima"], f["unidad"]),
        }
        for f in filas
    ]


def mostrar_detalle(filas):
    st.dataframe(
        filas_detalle(filas),
        hide_index=True,
        column_config={
            "Realizado": st.column_config.TextColumn(
                help="Semanales: veces de la meta de esta semana. Diarios: días cumplidos de los días desde su inicio"),
            "Cumplimiento": st.column_config.ProgressColumn(min_value=0, max_value=100, format="%d %%"),
            "Meta de días": st.column_config.TextColumn(
                help="Total de días marcados, aunque no sean seguidos. Vacío si el hábito no tiene meta de días"),
            "Racha actual": st.column_config.TextColumn(
                help="Diarios: días seguidos hasta hoy o ayer. Semanales: semanas seguidas que cumplieron la meta"),
        },
    )


# ---------- Página Hábitos: acciones ----------

def marcar(habito, fecha, boveda, carpetas_escritura):
    # Callback de los botones: escribe antes de que la página se vuelva a dibujar
    try:
        if ES_WEB:
            escrito = marcar_en_drive(habito, fecha, boveda, carpetas_escritura)
        else:
            escrito = escritor.marcar_habito(habito["ruta"], fecha, boveda, carpetas_escritura)
        if escrito:
            avisar("ok", f"{habito['nombre']}: marcado el {fecha:%d/%m/%Y}")
    except (ValueError, OSError, GoogleAuthError) as error:
        avisar("error", f"No pude marcar {habito['nombre']}: {error}")


def opciones_area(areas, actual=None):
    # "Sin área" + las áreas de la bóveda (+ el área actual si no está entre ellas)
    opciones = [SIN_AREA] + areas
    if actual and actual not in opciones:
        opciones.append(actual)
    return opciones


def campo_meta_dias(actual=None):
    # Campo opcional de los formularios: vacío = sin meta de días
    return st.number_input("Meta de días (opcional)", min_value=1, step=1, value=actual, placeholder="Sin meta",
                           help="Total de días marcados, aunque no sean seguidos. Al cumplirla puedes seguir marcando.")


@st.dialog("Nuevo hábito")
def dialogo_crear(boveda, carpetas_escritura, areas):
    with st.form("form_crear", border=False):
        nombre = st.text_input("Nombre", placeholder="Leer")
        frecuencia = st.selectbox("Frecuencia", habitos.FRECUENCIAS, format_func=texto_frecuencia)
        meta_dias = campo_meta_dias()
        area = st.selectbox("Área", opciones_area(areas))
        definicion = st.text_area("Qué cuenta como cumplido", placeholder="Una condición concreta y fácil de verificar")
        enviar = st.form_submit_button("Crear hábito", type="primary", icon=":material/add:")
    if enviar:
        try:
            ruta = escritor.crear_habito(boveda, carpetas_escritura, nombre, frecuencia, meta_dias,
                                         None if area == SIN_AREA else area, definicion)
        except (ValueError, OSError) as error:
            st.error(f"No pude crear el hábito: {error}", icon=":material/error:")
            return
        avisar("ok", f"Hábito creado: {ruta.name}")
        st.rerun()


@st.dialog("Editar hábito")
def dialogo_editar(habito, boveda, carpetas_escritura, areas):
    st.caption(habito["ruta"].name)
    frecuencias = habitos.FRECUENCIAS
    actual = habito["frecuencia"] if habito["frecuencia"] in frecuencias else frecuencias[0]
    opciones = opciones_area(areas, habito["area"])
    with st.form("form_editar", border=False):
        frecuencia = st.selectbox("Frecuencia", frecuencias, index=frecuencias.index(actual),
                                  format_func=texto_frecuencia)
        meta_dias = campo_meta_dias(habito["meta_dias"])
        area = st.selectbox("Área", opciones, index=opciones.index(habito["area"] or SIN_AREA))
        definicion = st.text_area("Qué cuenta como cumplido", habito["definicion"])
        notas = st.text_area("Notas", habito["notas"])
        guardar = st.form_submit_button("Guardar cambios", type="primary", icon=":material/save:")
    if guardar:
        try:
            escritor.editar_habito(habito["ruta"], boveda, carpetas_escritura, frecuencia, meta_dias,
                                   None if area == SIN_AREA else area, definicion, notas)
        except (ValueError, OSError) as error:
            st.error(f"No pude guardar: {error}", icon=":material/error:")
            return
        avisar("ok", f"{habito['nombre']}: cambios guardados")
        st.rerun()

    st.divider()
    confirmo = st.checkbox(f"Quiero borrar {habito['ruta'].name} y su registro")
    if st.button("Eliminar hábito", icon=":material/delete:", disabled=not confirmo):
        try:
            escritor.eliminar_habito(habito["ruta"], boveda, carpetas_escritura)
        except (ValueError, OSError) as error:
            st.error(f"No pude eliminar: {error}", icon=":material/error:")
            return
        avisar("ok", f"Hábito eliminado: {habito['ruta'].name}")
        st.rerun()


def mostrar_acciones(lista, boveda, carpetas_escritura, areas, hoy):
    # Una fila por hábito con Hoy, Ayer (desactivados si ya está marcado) y Editar (solo en el PC)
    ayer = hoy - timedelta(days=1)
    sin_permiso = not carpetas_escritura
    for h in lista:
        with st.container(horizontal=True, vertical_alignment="center"):
            st.text(h["nombre"], width="stretch")
            for etiqueta, fecha in (("Hoy", hoy), ("Ayer", ayer)):
                marcado = fecha in h["fechas"]
                st.button(
                    etiqueta,
                    key=f"marcar_{etiqueta}_{h['ruta']}",
                    icon=":material/check:" if marcado else ":material/add:",
                    disabled=marcado or sin_permiso,
                    help=f"{fecha:%d/%m/%Y}" + (" · ya marcado" if marcado else ""),
                    on_click=marcar,
                    args=(h, fecha, boveda, carpetas_escritura),
                )
            if not ES_WEB and st.button("", key=f"editar_{h['ruta']}", icon=":material/edit:",
                         disabled=sin_permiso, help=f"Editar {h['nombre']}"):
                dialogo_editar(h, boveda, carpetas_escritura, areas)


def pagina_habitos():
    ui.setup_page("Hábitos")
    st.title("Hábitos")
    st.caption("Semanales: avance de la semana. Diarios: avance del mes. Marca lo que cumpliste hoy o ayer.")
    mostrar_aviso()
    config, boveda, notas, errores, conflictos = cargar_o_detener()
    carpetas_escritura = config["carpetas"].get("escritura", [])
    areas = habitos.areas_disponibles(notas)
    lista = leer_lista_habitos(config, notas)
    hoy = fecha_hoy()

    mostrar_avisos_config(carpetas_escritura)
    if not lista:
        st.info("No hay hábitos." + ("" if ES_WEB else " Crea el primero con Nuevo hábito."), icon=":material/info:")
    else:
        filas = habitos.resumen(lista, hoy)
        mostrar_resumen(filas)
        mostrar_graficos(lista, hoy)
        st.subheader("Detalle")
        mostrar_detalle(filas)
        mostrar_avisos_habitos(lista)
        if carpetas_escritura or not ES_WEB:
            st.subheader("Marcar")
            mostrar_acciones(lista, boveda, carpetas_escritura, areas, hoy)

    # En la web no se crean, editan ni eliminan hábitos
    if not ES_WEB and st.button("Nuevo hábito", icon=":material/add:", disabled=not carpetas_escritura):
        dialogo_crear(boveda, carpetas_escritura, areas)
    mostrar_problemas(boveda, errores, conflictos)


# ---------- Página Listas ----------

def cambiar_lista(lista, contexto, accion, *datos):
    # Aplica un cambio a la lista, en la bóveda o en Drive. En la web solo marcar y agregar.
    boveda, carpetas_escritura, ids = contexto
    if not ES_WEB:
        return escritor.modificar_lista(lista["ruta"], boveda, carpetas_escritura, fecha_hoy(), accion, *datos)
    if accion not in (escritor.marcar_elemento, escritor.agregar_elemento):
        raise ValueError("este cambio solo se puede hacer en el PC")
    escritor.revisar_permiso(lista["ruta"], boveda, carpetas_escritura)
    return modificar_en_drive(ids[lista["ruta"]],
                              lambda texto: escritor.cambiar_lista(texto, fecha_hoy(), accion, *datos))


def marcar_casilla(clave, lista, contexto, elemento):
    # Callback de cada casilla: guarda en la nota el valor que quedó en pantalla
    try:
        cambiar_lista(lista, contexto, escritor.marcar_elemento, elemento, st.session_state[clave])
    except (ValueError, OSError, GoogleAuthError) as error:
        avisar("error", f"No pude cambiar «{elemento['texto']}»: {error}")
        # Cambia las claves de las casillas, para que vuelvan a mostrar lo que dice la nota
        st.session_state.fallos_listas = st.session_state.get("fallos_listas", 0) + 1


def agregar_a_lista(clave, lista, contexto):
    # Callback de Agregar: si falla, el texto escrito no se pierde
    try:
        cambiar_lista(lista, contexto, escritor.agregar_elemento, st.session_state[clave])
        st.session_state[clave] = ""
    except (ValueError, OSError, GoogleAuthError) as error:
        avisar("error", f"No pude agregar el elemento: {error}")


def guardar_dialogo(mensaje, lista, contexto, accion, *datos):
    # Aplica un cambio desde la ventana de edición y la cierra si resultó
    try:
        cambiar_lista(lista, contexto, accion, *datos)
    except (ValueError, OSError) as error:
        st.error(f"No pude guardar: {error}", icon=":material/error:")
        return
    avisar("ok", mensaje)
    st.rerun()


def texto_borrar(elemento):
    # "Quiero borrar este elemento y sus 3 subcasillas"
    if not elemento["principal"]:
        return "Quiero borrar esta subcasilla"
    cantidad = len(elemento["subcasillas"])
    if elemento["fin"] - elemento["linea"] > cantidad + 1:
        return "Quiero borrar este elemento y todo lo que tiene debajo en la nota"
    if cantidad == 0:
        return "Quiero borrar este elemento"
    return f"Quiero borrar este elemento y {'su subcasilla' if cantidad == 1 else f'sus {cantidad} subcasillas'}"


@st.dialog("Editar elemento")
def dialogo_elemento(elemento, lista, contexto):
    with st.form("form_elemento", border=False):
        texto = st.text_input("Texto", elemento["texto"])
        if st.form_submit_button("Guardar cambios", type="primary", icon=":material/save:"):
            guardar_dialogo("Cambios guardados", lista, contexto, escritor.editar_elemento, elemento, texto)
    if elemento["principal"]:
        with st.form("form_subcasilla", border=False):
            nueva = st.text_input("Nueva subcasilla", placeholder="Pedir cajas")
            if st.form_submit_button("Agregar subcasilla", icon=":material/add:"):
                guardar_dialogo("Subcasilla agregada", lista, contexto, escritor.agregar_subcasilla, elemento, nueva)
    st.divider()
    confirmo = st.checkbox(texto_borrar(elemento))
    if st.button("Borrar elemento", icon=":material/delete:", disabled=not confirmo):
        guardar_dialogo("Elemento borrado", lista, contexto, escritor.borrar_elemento, elemento)


def etiqueta_elemento(elemento):
    # Texto tachado si está marcado, y avance de sus subcasillas ("1 de 3")
    texto = ui.texto_literal(listas.texto_visible(elemento["texto"]))
    if elemento["hecho"]:
        texto = f"~~{texto}~~"
    subcasillas = elemento["subcasillas"]
    if subcasillas:
        texto += f" :gray[· {sum(s['hecho'] for s in subcasillas)} de {len(subcasillas)}]"
    return texto


def mostrar_casilla(elemento, lista, contexto, permiso):
    # Una fila: casilla y, solo en el PC, el lápiz para editar
    fallos = st.session_state.get("fallos_listas", 0)
    clave = f"{lista['nombre']}_{elemento['numero']}_{elemento['texto']}_{elemento['hecho']}_{fallos}"
    with st.container(horizontal=True, vertical_alignment="center"):
        if not elemento["principal"]:
            st.space("small")
        with st.container(width="stretch"):  # así un texto largo conserva la sangría en el teléfono
            st.checkbox(etiqueta_elemento(elemento), elemento["hecho"], key=f"casilla_{clave}", wrap=True,
                        disabled=not permiso, on_change=marcar_casilla,
                        args=(f"casilla_{clave}", lista, contexto, elemento))
        if not ES_WEB and st.button("", key=f"lapiz_{clave}", icon=":material/edit:", type="tertiary",
                                    disabled=not permiso, help="Editar"):
            dialogo_elemento(elemento, lista, contexto)


def mostrar_elementos(elementos, lista, contexto, permiso):
    with st.container(gap="small" if ES_WEB else None):
        for elemento in elementos:
            mostrar_casilla(elemento, lista, contexto, permiso)
            for subcasilla in elemento["subcasillas"]:
                mostrar_casilla(subcasilla, lista, contexto, permiso)


def mostrar_lista(lista, contexto, permiso):
    cantidad = len(lista["pendientes"])
    st.subheader(ui.texto_literal(lista["titulo"]))
    st.caption(f"{cantidad} {'pendiente' if cantidad == 1 else 'pendientes'}"
               + (f" · Actualizada {lector.fecha_texto(lista['actualizado'])}" if lista["actualizado"] else ""))
    clave = f"nuevo_{lista['nombre']}"
    with st.form(f"form_{clave}", border=False):
        with st.container(horizontal=True):
            st.text_input("Nuevo elemento", key=clave, placeholder="Nuevo elemento", label_visibility="collapsed")
            st.form_submit_button("Agregar", type="primary", icon=":material/add:", disabled=not permiso,
                                  on_click=agregar_a_lista, args=(clave, lista, contexto))
    mostrar_elementos(lista["pendientes"], lista, contexto, permiso)
    if lista["completados"]:
        with st.expander(f"Completados ({len(lista['completados'])})", key=f"completados_{lista['nombre']}"):
            mostrar_elementos(lista["completados"], lista, contexto, permiso)


def tareas_para_listas(config):
    # (hay_google, tareas). Sin Google configurado no sale el botón; tareas es None si no se pudo leer.
    try:
        acceso = acceso_google(config)
    except (OSError, ValueError, KeyError):
        return True, None
    return bool(acceso), leer_google(GOOGLE_TASKS, leer_tareas, acceso) if acceso else None


def mostrar_google_tasks(tareas):
    # Tareas pendientes, una lista a la vez. Solo lectura: se completan en Google Tasks.
    st.subheader(GOOGLE_TASKS)
    if tareas is not None:
        st.caption(f"{len(tareas)} {'pendiente' if len(tareas) == 1 else 'pendientes'} · Solo lectura")
    avisar_si_falta(GOOGLE_TASKS, tareas)
    st.link_button("Abrir Tasks", ENLACES_AGENDA["Tasks"], icon=":material/open_in_new:", type="tertiary")
    grupos = google_lectura.agrupar_por_lista(tareas or [])
    if not grupos:
        return
    nombre = st.pills("Lista de Google Tasks", list(grupos), default=next(iter(grupos)), required=True,
                      key="lista_google", format_func=lambda n: f"{ui.texto_literal(n)} · {len(grupos[n])}",
                      label_visibility="collapsed")
    hoy = fecha_hoy()
    for t in grupos[nombre]:
        with st.container(gap=None):
            st.markdown(con_atrasada(t["titulo"], t["vence"] is not None and t["vence"] < hoy))
            st.caption(lector.fecha_texto(t["vence"]) or "Sin fecha")


def etiqueta_lista(nombre, todas, tareas):
    # "Mudanza · 3"; Google Tasks va sin número si no se pudo leer
    if nombre == GOOGLE_TASKS:
        return nombre if tareas is None else f"{nombre} · {len(tareas)}"
    lista = todas[nombre]
    return f"{ui.texto_literal(lista['titulo'])} · {len(lista['pendientes'])}"


def pagina_listas():
    ui.setup_page("Listas")
    st.title("Listas")
    mostrar_aviso()
    config, boveda, notas, errores, conflictos = cargar_o_detener()
    carpetas_escritura = config["carpetas"].get("escritura", [])
    todas = {lista["nombre"]: lista for lista in listas.leer_listas(notas)}
    hay_google, tareas = tareas_para_listas(config)
    if not todas:
        st.info("No hay listas." + ("" if ES_WEB else " Crea una con Crear nota."), icon=":material/info:")
    opciones = list(todas) + ([GOOGLE_TASKS] if hay_google else [])
    nombre = None
    if opciones:
        inicial = listas.LISTA_INICIAL if listas.LISTA_INICIAL in todas else opciones[0]
        nombre = st.pills("Lista", opciones, default=inicial, required=True, key="lista_elegida",
                          format_func=lambda n: etiqueta_lista(n, todas, tareas),
                          label_visibility="collapsed")
    if nombre == GOOGLE_TASKS:
        mostrar_google_tasks(tareas)
    elif nombre:
        lista = todas[nombre]
        permiso = escritor.ruta_permitida(lista["ruta"], boveda, carpetas_escritura)
        if not permiso and not ES_WEB:
            st.warning("Para cambiar las listas desde la app, agrega \"Listas\" a escritura en config.toml.",
                       icon=":material/warning:")
        mostrar_lista(lista, (boveda, carpetas_escritura, config.get("ids", {})), permiso)
    mostrar_problemas(boveda, errores, conflictos)


# ---------- Página Notas ----------

def abrir_nota(nota):
    # Callback: abre la nota aquí mismo; las listas tienen su propia página
    if nota["carpeta"] == "Listas":
        if nota["propiedades"].get("tipo") == "lista":
            st.session_state.lista_elegida = nota["nombre"]
        st.switch_page(PAGINA_LISTAS)
    st.session_state.nota_abierta = nota["id"]


def cerrar_nota():
    # Callback de «Notas»: con cambios sin guardar se queda en la edición
    edicion = st.session_state.get("nota_edicion")
    if edicion and st.session_state.texto_nota != escritor.en_una_forma(edicion["original"]):
        avisar("error", "Tienes cambios sin guardar. Guárdalos o pulsa Cancelar.")
        return
    cancelar_edicion()
    st.session_state.pop("nota_abierta", None)


def empezar_edicion(nota):
    # Callback del lápiz: guarda el contenido exacto del archivo, para saber después si cambió
    try:
        original = escritor.leer(nota["ruta"])
    except (OSError, UnicodeDecodeError) as error:
        avisar("error", f"No pude abrir la nota para editarla: {error}")
        return
    st.session_state.nota_edicion = {"nueva": False, "ruta": nota["ruta"], "nombre": nota["nombre"], "carpeta": nota["carpeta"],
                                     "original": original, "texto": escritor.en_una_forma(original)}


def recordar_texto():
    # Callback del cuadro: así el texto sin guardar sigue ahí al volver de otra página
    st.session_state.nota_edicion["texto"] = st.session_state.texto_nota


def cancelar_edicion():
    st.session_state.pop("nota_edicion", None)


def guardar_nota(edicion, boveda, carpetas_escritura):
    # Callback de Guardar cambios: si falla, la edición sigue abierta con el texto escrito
    try:
        escribio = escritor.editar_nota(edicion["ruta"], boveda, carpetas_escritura, edicion["original"],
                                        st.session_state.texto_nota, fecha_hoy())
    except (ValueError, OSError) as error:
        avisar("error", ui.texto_literal(f"No pude guardar: {error}."))
        return
    cancelar_edicion()
    avisar("ok", ui.texto_literal(f"{edicion['nombre']}: {'cambios guardados' if escribio else 'sin cambios'}"))


def guardar_nueva(edicion, boveda, carpetas_escritura):
    # Callback de Guardar nota: recién aquí se crea el archivo. Si falla, el texto sigue en pantalla.
    try:
        ruta = escritor.crear_nota(boveda, carpetas_escritura, edicion["tipo"], edicion["nombre"],
                                   st.session_state.texto_nota, fecha_hoy())
    except (ValueError, OSError) as error:
        avisar("error", ui.texto_literal(f"No pude guardar: {error}."))
        return
    cancelar_edicion()
    avisar("creada", f"Nota creada en {plantillas.TITULOS_CARPETA[edicion['tipo']]}")
    if edicion["tipo"] == "lista":
        st.session_state.lista_elegida = ruta.stem
        st.switch_page(PAGINA_LISTAS)
    st.session_state.nota_abierta = ruta.relative_to(boveda).as_posix()


def boton_nota(nota, detalle, clave):
    # Fila que abre una nota: "Mudanza · activo"
    texto = ui.texto_literal(nota["nombre"]) + (f" :gray[· {ui.texto_literal(detalle)}]" if detalle else "")
    st.button(texto, key=f"{clave}_{nota['id']}", type="tertiary", wrap=True, on_click=abrir_nota, args=(nota,))


def desplegar_carpetas(claves, abrir):
    # Callback: abre o cierra todas las carpetas
    for clave in claves:
        st.session_state[clave] = abrir


def mostrar_carpetas(todas, carpetas_datos):
    # Solo las carpetas que la app lee
    claves = {carpeta: f"carpeta_{carpeta}" for carpeta in navegador.CARPETAS if carpeta in carpetas_datos}
    abrir = not all(st.session_state.get(clave) for clave in claves.values())  # todas abiertas: ofrece contraer
    with st.container(horizontal_alignment="right"):
        st.button("Expandir todas" if abrir else "Contraer todas", key="desplegar_carpetas", type="tertiary",
                  icon=":material/unfold_more:" if abrir else ":material/unfold_less:",
                  on_click=desplegar_carpetas, args=(list(claves.values()), abrir))
    for carpeta, clave in claves.items():
        titulo, propias = navegador.CARPETAS[carpeta][0], navegador.notas_de(todas, carpeta)
        with st.expander(f"{titulo} ({len(propias)})", key=clave, on_change="rerun"):
            if not propias:
                st.caption("Sin notas")
            for nota in propias:
                boton_nota(nota, nota["propiedades"].get("estado"), "abrir")


def mostrar_resultados(todas, texto):
    resultados = navegador.buscar(todas, texto)
    if not resultados:
        st.info(f"Ninguna nota contiene «{ui.texto_literal(texto)}».", icon=":material/info:")
        return
    st.caption("1 nota" if len(resultados) == 1 else f"{len(resultados)} notas")
    for nota, parte in resultados:
        with st.container(gap=None):
            boton_nota(nota, navegador.CARPETAS[nota["carpeta"]][0], "resultado")
            if parte:
                antes, coincidencia, despues = map(ui.escapar, parte)
                st.caption(f"{antes}**{coincidencia}**{despues}")


def datos_principales(nota):
    # "Proyecto · Activo · Actualizada 24/12/2026 · Vence 15/01/2027"
    p = nota["propiedades"]
    partes = [navegador.TIPOS[nota["carpeta"]]]
    if p.get("estado"):
        partes.append(str(p["estado"]).capitalize())
    if p.get("actualizado"):
        partes.append(f"Actualizada {lector.fecha_texto(p['actualizado'])}")
    if p.get("vence"):
        partes.append(f"Vence {lector.fecha_texto(p['vence'])}")
    return " · ".join(partes)


def texto_fuente(fuente):
    # Una dirección web se puede pulsar (se abre en otra pestaña); lo demás se muestra tal cual
    texto = ui.texto_literal(fuente)
    direccion = str(fuente).strip()
    return f"[{texto}](<{direccion}>)" if re.fullmatch(r"https?://[^\s<>]+", direccion) else texto


def contenido_con_enlaces(contenido, indice):
    # Los [[enlaces]] se ven en color, o en gris si no están disponibles. No se pulsan.
    def enlace(destino, visible):
        texto = ui.texto_literal(visible)
        if not destino or navegador.clave(destino) in indice:
            return f":primary[{texto}]"
        return f":gray[{texto} (no disponible)]"
    # Dos espacios al final conservan los saltos de línea, como en Obsidian
    return navegador.cambiar_enlaces(navegador.bajar_titulos(contenido), enlace).replace("\n", "  \n")


def mostrar_enlaces(nota, todas, indice):
    salientes, entrantes = st.columns(2)
    with salientes:
        st.markdown("**Enlaza a**")
        enlaces = navegador.enlaza_a(nota, indice)
        for destino, otra in enlaces:
            if otra:
                boton_nota(otra, navegador.TIPOS[otra["carpeta"]], "saliente")
            else:
                st.button(f"{ui.texto_literal(destino)} · no disponible", key=f"saliente_{destino}",
                          type="tertiary", wrap=True, disabled=True)
        if not enlaces:
            st.caption("Ninguna nota")
    with entrantes:
        st.markdown("**La enlazan**")
        enlaces = navegador.la_enlazan(nota, todas, indice)
        for otra in enlaces:
            boton_nota(otra, navegador.TIPOS[otra["carpeta"]], "entrante")
        if not enlaces:
            st.caption("Ninguna nota")


def mostrar_nota(nota, todas, permiso):
    titulo, contenido = navegador.titulo_y_contenido(nota)
    indice = navegador.crear_indice(todas)
    with st.container(horizontal=True, vertical_alignment="center"):
        st.title(ui.texto_literal(titulo), width="stretch")
        if not ES_WEB:
            st.button("", key="editar_nota", icon=":material/edit:", type="tertiary", help="Editar",
                      disabled=not permiso, on_click=empezar_edicion, args=(nota,))
    mostrar_aviso()
    st.caption(ui.texto_literal(datos_principales(nota)))
    if not permiso and not ES_WEB:
        st.warning(f"Para editar esta nota desde la app, agrega \"{nota['carpeta']}\" a escritura en config.toml.",
                   icon=":material/warning:")
    if nota["propiedades"].get("proximo_paso"):
        st.markdown(f"**Próximo paso:** {ui.texto_literal(nota['propiedades']['proximo_paso'])}")
    if nota["propiedades"].get("fuente"):
        st.markdown(f"**Fuente:** {texto_fuente(nota['propiedades']['fuente'])}")
    with st.container(border=True):
        if contenido.strip():
            st.markdown(contenido_con_enlaces(contenido, indice))
        else:
            st.caption("La nota no tiene texto.")
    mostrar_enlaces(nota, todas, indice)


def mostrar_edicion(edicion, boveda, carpetas_escritura, areas):
    # Un solo cuadro con la nota completa, nueva o existente. El texto se conserva aunque cambies de página.
    nueva = edicion["nueva"]
    st.title(ui.texto_literal(edicion["nombre"]))
    if nueva:
        st.caption(ui.texto_literal(f"Nota nueva · se guardará en {edicion['ruta'].relative_to(boveda).as_posix()}"))
    else:
        st.caption(f"{navegador.CARPETAS[edicion['carpeta']][0]} · Se edita la nota completa, con su encabezado")
    st.text_area("Nota completa", edicion["texto"], key="texto_nota", height=440 if nueva else 560,
                 label_visibility="collapsed", on_change=recordar_texto)
    if nueva and edicion["tipo"] in plantillas.CON_AREA:
        st.caption(ui.texto_literal(f"Áreas disponibles: {' · '.join(areas) or 'ninguna todavía'}"))
    with st.container(horizontal=True):
        st.button("Guardar nota" if nueva else "Guardar cambios", type="primary", icon=":material/save:",
                  on_click=guardar_nueva if nueva else guardar_nota, args=(edicion, boveda, carpetas_escritura))
        st.button("Cancelar", on_click=cancelar_edicion)
    mostrar_aviso()  # debajo de los botones: si va arriba, se corren cuando desaparece


def pagina_notas():
    ui.setup_page("Notas")
    config, boveda, leidas, errores, conflictos = cargar_o_detener()
    carpetas_escritura = config["carpetas"].get("escritura", [])
    todas = navegador.preparar(leidas, boveda)
    edicion = None if ES_WEB else st.session_state.get("nota_edicion")
    abierta = st.session_state.get("nota_abierta")

    if edicion or abierta:
        st.space("small")  # sin esto, la barra superior tapa el botón
        st.button("Notas", key="volver_notas", icon=":material/arrow_back:", type="tertiary", on_click=cerrar_nota)
    if edicion:
        # No depende de la nota leída: pudo cambiar o moverse en Obsidian
        mostrar_edicion(edicion, boveda, carpetas_escritura, habitos.areas_disponibles(leidas))
        return
    if abierta:
        nota = next((n for n in todas if n["id"] == abierta), None)
        if nota:
            mostrar_nota(nota, todas, escritor.ruta_permitida(nota["ruta"], boveda, carpetas_escritura))
        else:
            mostrar_aviso()
            st.info("No encuentro esta nota. Puede que se haya movido o que su encabezado tenga un error.",
                    icon=":material/info:")
            mostrar_problemas(boveda, errores, conflictos)
        return

    st.title("Notas")
    mostrar_aviso()
    texto = st.text_input("Buscar", key="buscar_notas", placeholder="Buscar en nombres y texto", type="search",
                          icon=":material/search:", label_visibility="collapsed", persist_state="page")
    if texto.strip():
        mostrar_resultados(todas, texto)
    else:
        mostrar_carpetas(todas, config["carpetas"]["datos"])
    mostrar_problemas(boveda, errores, conflictos)


# ---------- Crear nota (solo en el PC) ----------

def empezar_nueva(tipo, titulo):
    # Deja la plantilla lista para la página Notas. No crea el archivo.
    config = lector.cargar_config()
    boveda = Path(config["rutas"]["boveda"])
    titulo = " ".join(titulo.split())
    ruta = escritor.ruta_nueva(boveda, config["carpetas"].get("escritura", []), tipo, titulo)
    texto = plantillas.rellenar(tipo, titulo, fecha_hoy())
    st.session_state.nota_edicion = {"nueva": True, "tipo": tipo, "ruta": ruta, "nombre": titulo,
                                     "original": texto, "texto": texto}
    st.session_state.pop("nota_abierta", None)


@st.dialog("Crear nota")
def dialogo_nueva():
    if st.session_state.get("nota_edicion"):
        st.warning("Hay una nota abierta para editar. Guárdala o pulsa Cancelar antes de crear otra.",
                   icon=":material/warning:")
        st.page_link(PAGINA_NOTAS, label="Ir a la nota", icon=":material/arrow_forward:")
        return
    with st.form("form_nueva", border=False):
        titulo = st.text_input("Título", placeholder="Curso de fotografía")
        tipo = st.pills("Tipo de nota", list(plantillas.NOMBRES), default="proyecto", required=True,
                        format_func=plantillas.NOMBRES.get)
        continuar = st.form_submit_button("Continuar", type="primary", icon=":material/arrow_forward:")
    if continuar:
        try:
            empezar_nueva(tipo, titulo)
        except (SystemExit, KeyError, ValueError, OSError) as error:
            st.error(ui.texto_literal(f"No pude continuar: {error}."), icon=":material/error:")
        else:
            st.switch_page(PAGINA_NOTAS)
    st.caption("¿Es un evento o una tarea? Se crea en Google.")
    with st.container(horizontal=True):
        for nombre, sitio in (("Evento", "Calendar"), ("Tarea", "Tasks")):
            st.link_button(nombre, ENLACES_AGENDA[sitio], icon=":material/open_in_new:", type="tertiary")


# ---------- Navegación ----------

if ES_WEB:
    exigir_login()
    mostrar_botones_web()

# Páginas con nombre propio: otras páginas llevan a ellas
PAGINA_PROYECTOS = st.Page(pagina_proyectos, title="Proyectos", icon=":material/folder:", url_path="proyectos",
                           help="Proyectos activos con su área, próximo paso y fechas.")
PAGINA_LISTAS = st.Page(pagina_listas, title="Listas", icon=":material/checklist:", url_path="listas",
                        help="Listas de la bóveda, con sus pendientes y completados, y tareas de Google Tasks.")
PAGINA_NOTAS = st.Page(pagina_notas, title="Notas", icon=":material/description:", url_path="notas",
                       help="Proyectos, áreas, hábitos y recursos: buscar, leer y seguir sus enlaces."
                            + ("" if ES_WEB else " Permite editarlos."))

pagina = st.navigation([
    st.Page(pagina_hoy, title="Hoy", icon=":material/today:", default=True,
            help="Agenda y hábitos del día, y proyectos que vencen en los próximos 7 días."),
    PAGINA_PROYECTOS,
    st.Page(pagina_habitos, title="Hábitos", icon=":material/task_alt:", url_path="habitos",
            help="Resumen semanal y mensual, calendario y registro de hábitos."
                 + ("" if ES_WEB else " Permite crearlos, editarlos y marcarlos.")),
    PAGINA_LISTAS,
    PAGINA_NOTAS,
])
if not ES_WEB and st.sidebar.button("Crear nota", icon=":material/add:", width="stretch"):
    dialogo_nueva()
pagina.run()
