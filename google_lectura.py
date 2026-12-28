"""Lectura de Google Calendar y Google Tasks (Fase 4). Solo lee: los permisos no dejan escribir.

La autorización (client_id, client_secret y refresh_token) la crea autorizar_google.py.
En el PC vive en un archivo fuera del repositorio; en la web, en los Secrets.
"""
import ssl

import requests
from google.auth.transport.requests import AuthorizedSession, Request
from google.oauth2.credentials import Credentials
from requests.adapters import HTTPAdapter

from drive import pedir

CALENDAR = "https://www.googleapis.com/auth/calendar.events.readonly"
TASKS = "https://www.googleapis.com/auth/tasks.readonly"
URL_TOKEN = "https://oauth2.googleapis.com/token"
URL_EVENTOS = "https://www.googleapis.com/calendar/v3/calendars/primary/events"
URL_LISTAS = "https://tasks.googleapis.com/tasks/v1/users/@me/lists"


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


def probar_calendar(sesion):
    # Pide un solo evento del calendario principal; da error si Google no deja leerlo
    pedir(sesion, URL_EVENTOS, {"maxResults": 1})


def probar_tasks(sesion):
    # Pide una sola lista de tareas; da error si Google no deja leerlas
    pedir(sesion, URL_LISTAS, {"maxResults": 1})
