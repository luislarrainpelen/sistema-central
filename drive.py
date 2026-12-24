"""Conexión con Drive para la versión web (Fase 2). La app del PC no usa este archivo.

Descarga las notas .md de las carpetas compartidas con la cuenta de servicio,
para que lector.py las lea igual que en el PC. Solo escribe al marcar un hábito:
agrega la fecha a la nota que ya existe. No crea ni borra archivos.
"""
from google.auth.transport.requests import AuthorizedSession
from google.oauth2.service_account import Credentials

import escritor

LEER = ["https://www.googleapis.com/auth/drive.readonly"]
ESCRIBIR = ["https://www.googleapis.com/auth/drive"]  # solo se usa al marcar
URL = "https://www.googleapis.com/drive/v3/files"
URL_SUBIR = "https://www.googleapis.com/upload/drive/v3/files"
CARPETA = "application/vnd.google-apps.folder"


def conectar(cuenta, permiso):
    return AuthorizedSession(Credentials.from_service_account_info(cuenta, scopes=permiso))


def pedir(sesion, url, parametros):
    # Consulta a Drive; si Google la rechaza, lanza un error
    respuesta = sesion.get(url, params=parametros, timeout=30)
    respuesta.raise_for_status()
    return respuesta


def listar(sesion):
    # Todo lo que ve la cuenta de servicio (Drive responde por páginas)
    archivos, pagina = [], None
    while True:
        datos = pedir(sesion, URL, {
            "q": "trashed = false",
            "fields": "nextPageToken, files(id, name, mimeType, parents)",
            "pageSize": 1000,
            "pageToken": pagina,
        }).json()
        archivos += datos["files"]
        pagina = datos.get("nextPageToken")
        if not pagina:
            return archivos


def nombre_seguro(nombre):
    # Un nombre con barras o ".." podría escribir fuera de la carpeta temporal
    return nombre not in (".", "..") and "/" not in nombre and "\\" not in nombre


def bajar_carpeta(sesion, archivos, id_carpeta, destino, ids):
    # Descarga las notas .md de una carpeta y de sus subcarpetas, y anota el id de cada una
    destino.mkdir(exist_ok=True)
    for archivo in archivos:
        if id_carpeta not in archivo.get("parents", []) or not nombre_seguro(archivo["name"]):
            continue
        ruta = destino / archivo["name"]
        if archivo["mimeType"] == CARPETA:
            bajar_carpeta(sesion, archivos, archivo["id"], ruta, ids)
        elif ruta.suffix == ".md":
            ruta.write_bytes(pedir(sesion, f"{URL}/{archivo['id']}", {"alt": "media"}).content)
            ids[ruta] = archivo["id"]


def descargar(cuenta, carpetas_datos, destino):
    # Descarga solo las carpetas pedidas. Devuelve el id de cada nota
    # y los nombres de las carpetas que no están compartidas.
    sesion = conectar(cuenta, LEER)
    archivos = listar(sesion)
    visibles = {a["id"] for a in archivos}
    ids, faltan = {}, []
    for nombre in carpetas_datos:
        # Carpeta principal: la cuenta no ve la carpeta que la contiene
        raiz = next((a for a in archivos if a["name"] == nombre and a["mimeType"] == CARPETA
                     and not visibles.intersection(a.get("parents", []))), None)
        if raiz:
            bajar_carpeta(sesion, archivos, raiz["id"], destino / nombre, ids)
        else:
            faltan.append(nombre)
    return ids, faltan


def marcar(cuenta, id_nota, fecha):
    # Baja la versión actual de la nota, agrega la fecha y la sube.
    # Devuelve True si escribió, False si ya estaba marcada.
    sesion = conectar(cuenta, ESCRIBIR)
    texto = pedir(sesion, f"{URL}/{id_nota}", {"alt": "media"}).content.decode("utf-8")
    nuevo = escritor.agregar_al_registro(texto, fecha.strftime("%d/%m/%Y"))
    if nuevo is None:
        return False
    respuesta = sesion.patch(f"{URL_SUBIR}/{id_nota}", params={"uploadType": "media"},
                             data=nuevo.encode("utf-8"), headers={"Content-Type": "text/markdown"}, timeout=30)
    respuesta.raise_for_status()
    return True
