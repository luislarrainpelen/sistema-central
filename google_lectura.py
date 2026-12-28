"""Lectura de Google Calendar y Google Tasks (Fase 4). Solo lee: los permisos no dejan escribir.

La autorización (client_id, client_secret y refresh_token) la crea autorizar_google.py.
En el PC vive en un archivo fuera del repositorio; en la web, en los Secrets.
"""
import ssl
from datetime import date, datetime, time, timedelta

import requests
from google.auth.transport.requests import AuthorizedSession, Request
from google.oauth2.credentials import Credentials
from requests.adapters import HTTPAdapter

CALENDAR = "https://www.googleapis.com/auth/calendar.events.readonly"
TASKS = "https://www.googleapis.com/auth/tasks.readonly"
URL_TOKEN = "https://oauth2.googleapis.com/token"
URL_EVENTOS = "https://www.googleapis.com/calendar/v3/calendars/primary/events"
URL_LISTAS = "https://tasks.googleapis.com/tasks/v1/users/@me/lists"
URL_TAREAS = "https://tasks.googleapis.com/tasks/v1/lists/{}/tasks"


def usar_certificados_del_sistema(sesion):
    # Un antivirus que revisa las conexiones (Avast) usa un certificado propio, que está en Windows
    # pero no en Python. Así se acepta sin dejar de comprobar los certificados.
    sesion.mount("https://", AdaptadorSistema())
    return sesion


class AdaptadorSistema(HTTPAdapter):
    def init_poolmanager(self, *args, **opciones):
        super().init_poolmanager(*args, ssl_context=ssl.create_default_context(), **opciones)


def conectar(acceso):
    # acceso: diccionario con client_id, client_secret y refresh_token
    credenciales = Credentials(
        None, refresh_token=acceso["refresh_token"], token_uri=URL_TOKEN,
        client_id=acceso["client_id"], client_secret=acceso["client_secret"],
    )
    renovar = Request(usar_certificados_del_sistema(requests.Session()))
    return usar_certificados_del_sistema(AuthorizedSession(credenciales, auth_request=renovar))


def pedir(sesion, url, parametros):
    # Consulta a Google; si la rechaza o tarda demasiado, lanza un error
    respuesta = sesion.get(url, params=parametros, timeout=10)
    respuesta.raise_for_status()
    return respuesta.json()


def pedir_todo(sesion, url, parametros):
    # Google responde por páginas: junta los elementos de todas
    elementos, pagina = [], None
    while True:
        datos = pedir(sesion, url, {**parametros, "pageToken": pagina})
        elementos += datos.get("items", [])
        pagina = datos.get("nextPageToken")
        if not pagina:
            return elementos


def probar_calendar(sesion):
    # Pide un solo evento del calendario principal; da error si Google no deja leerlo
    pedir(sesion, URL_EVENTOS, {"maxResults": 1})


def probar_tasks(sesion):
    # Pide una sola lista de tareas; da error si Google no deja leerlas
    pedir(sesion, URL_LISTAS, {"maxResults": 1})


# ---------- Eventos ----------

def leer_eventos(sesion, hoy, zona):
    # Eventos de hoy del calendario principal. zona = None usa la hora de este PC.
    # inicio y fin son None en los eventos de todo el día.
    desde = datetime.combine(hoy, time.min, tzinfo=zona).astimezone(zona)
    hasta = datetime.combine(hoy + timedelta(days=1), time.min, tzinfo=zona).astimezone(zona)
    eventos = []
    for e in pedir_todo(sesion, URL_EVENTOS, {"timeMin": desde.isoformat(), "timeMax": hasta.isoformat(),
                                              "singleEvents": "true", "orderBy": "startTime"}):
        titulo = e.get("summary") or "(Sin título)"
        if "date" in e["start"]:
            # La fecha final de Google es el día siguiente al último del evento
            if date.fromisoformat(e["start"]["date"]) <= hoy < date.fromisoformat(e["end"]["date"]):
                eventos.append({"titulo": titulo, "inicio": None, "fin": None})
        else:
            inicio, fin = (datetime.fromisoformat(e[c]["dateTime"]).astimezone(zona) for c in ("start", "end"))
            eventos.append({"titulo": titulo, "inicio": inicio, "fin": fin})
    return eventos


def texto_hora(evento, hoy):
    # "Todo el día", "10:30" o, si empezó otro día y termina hoy, "Hasta 10:30"
    inicio, fin = evento["inicio"], evento["fin"]
    if inicio is None or (inicio.date() < hoy < fin.date()):
        return "Todo el día"
    return f"{inicio:%H:%M}" if inicio.date() == hoy else f"Hasta {fin:%H:%M}"


# ---------- Tareas ----------

def leer_tareas(sesion):
    # Tareas pendientes de todas las listas. Google solo entrega la fecha, no la hora.
    tareas = []
    for lista in pedir_todo(sesion, URL_LISTAS, {}):
        for t in pedir_todo(sesion, URL_TAREAS.format(lista["id"]),
                            {"showCompleted": "false", "showAssigned": "true", "maxResults": 100}):
            tareas.append({"titulo": t.get("title") or "(Sin título)", "lista": lista["title"],
                           "vence": date.fromisoformat(t["due"][:10]) if t.get("due") else None})
    return tareas


def agrupar_por_lista(tareas):
    # {lista: tareas}, cada una de la más atrasada a la más lejana y al final las que no tienen fecha
    grupos = {}
    for t in sorted(tareas, key=lambda t: t["vence"] or date.max):
        grupos.setdefault(t["lista"], []).append(t)
    # Las listas van en el orden de Google
    return {nombre: grupos[nombre] for nombre in dict.fromkeys(t["lista"] for t in tareas)}


# ---------- Agenda ----------

def armar_agenda(eventos, tareas, ahora):
    # Orden: eventos de todo el día, eventos por hora, tareas atrasadas y tareas de hoy.
    # Quita los eventos que ya terminaron y las tareas futuras o sin fecha.
    hoy = ahora.date()
    vigentes = [e for e in eventos if e["fin"] is None or e["fin"] > ahora]
    vigentes.sort(key=lambda e: (texto_hora(e, hoy) != "Todo el día", e["inicio"] or ahora))
    del_dia = sorted((t for t in tareas if t["vence"] and t["vence"] <= hoy), key=lambda t: t["vence"])
    return ([{"cuando": texto_hora(e, hoy), "titulo": e["titulo"], "atrasada": False} for e in vigentes]
            + [{"cuando": "Tarea", "titulo": t["titulo"], "atrasada": t["vence"] < hoy} for t in del_dia])
