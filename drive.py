"""Lector de Drive para la versión web (Fase 2, paso 1). Solo lee.

Descarga las notas .md de las carpetas compartidas con la cuenta de servicio,
para que lector.py las lea igual que en el PC. La app del PC no usa este archivo.
"""
from google.auth.transport.requests import AuthorizedSession
from google.oauth2.service_account import Credentials

PERMISO = ["https://www.googleapis.com/auth/drive.readonly"]  # solo lectura
URL = "https://www.googleapis.com/drive/v3/files"
CARPETA = "application/vnd.google-apps.folder"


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


def bajar_carpeta(sesion, archivos, id_carpeta, destino):
    # Descarga las notas .md de una carpeta y de sus subcarpetas
    destino.mkdir(exist_ok=True)
    for archivo in archivos:
        if id_carpeta not in archivo.get("parents", []) or not nombre_seguro(archivo["name"]):
            continue
        ruta = destino / archivo["name"]
        if archivo["mimeType"] == CARPETA:
            bajar_carpeta(sesion, archivos, archivo["id"], ruta)
        elif ruta.suffix == ".md":
            ruta.write_bytes(pedir(sesion, f"{URL}/{archivo['id']}", {"alt": "media"}).content)


def descargar(cuenta, carpetas_datos, destino):
    # Descarga solo las carpetas pedidas. Devuelve los nombres de las que no están compartidas.
    sesion = AuthorizedSession(Credentials.from_service_account_info(cuenta, scopes=PERMISO))
    archivos = listar(sesion)
    visibles = {a["id"] for a in archivos}
    faltan = []
    for nombre in carpetas_datos:
        # Carpeta principal: la cuenta no ve la carpeta que la contiene
        raiz = next((a for a in archivos if a["name"] == nombre and a["mimeType"] == CARPETA
                     and not visibles.intersection(a.get("parents", []))), None)
        if raiz:
            bajar_carpeta(sesion, archivos, raiz["id"], destino / nombre)
        else:
            faltan.append(nombre)
    return faltan
