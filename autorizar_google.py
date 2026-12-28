"""Autoriza una vez la lectura de Google Calendar y Tasks (Fase 4). Lo ejecuta solo el dueño de la cuenta.

Uso (desde la carpeta codigo), con el JSON que descargaste al crear el cliente:
    ..\\.venv\\Scripts\\python.exe autorizar_google.py "RUTA\\DEL\\ARCHIVO.json"
Abre el navegador para que aceptes, guarda google.toml junto al JSON y prueba la lectura.
No muestra claves, eventos ni tareas. Para comprobar de nuevo un google.toml que ya existe:
    ..\\.venv\\Scripts\\python.exe autorizar_google.py "RUTA\\google.toml"
"""
import base64
import hashlib
import json
import secrets
import sys
import tomllib
import webbrowser
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlencode, urlsplit

import requests
from google.auth.exceptions import GoogleAuthError

import google_lectura

URL_PERMISO = "https://accounts.google.com/o/oauth2/v2/auth"
CARPETA_CODIGO = Path(__file__).resolve().parent


class Respuesta(BaseHTTPRequestHandler):
    # Recibe en este PC la respuesta de Google después de aceptar
    timeout = 10

    def do_GET(self):
        datos = {clave: valor[0] for clave, valor in parse_qs(urlsplit(self.path).query).items()}
        if "state" in datos:
            self.server.datos = datos
        self.send_response(200)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.end_headers()
        self.wfile.write("Listo. Cierra esta pestaña y vuelve a PowerShell.".encode())

    def log_message(self, *_):
        pass  # sin esto, el código de Google quedaría escrito en la consola


def pedir_permiso(cliente):
    # Abre el navegador y espera a que aceptes. Devuelve la respuesta de Google con el token.
    # "verificador" y "estado" impiden que otro programa aproveche la respuesta (PKCE)
    verificador, estado = secrets.token_urlsafe(64), secrets.token_urlsafe(32)
    huella = base64.urlsafe_b64encode(hashlib.sha256(verificador.encode()).digest()).rstrip(b"=").decode()
    with HTTPServer(("127.0.0.1", 0), Respuesta) as servidor:
        servidor.datos, servidor.timeout = None, 1  # vuelve cada segundo, para que Ctrl+C funcione
        direccion = f"http://127.0.0.1:{servidor.server_port}"
        webbrowser.open(f"{URL_PERMISO}?" + urlencode({
            "client_id": cliente["client_id"], "redirect_uri": direccion, "response_type": "code",
            "scope": f"{google_lectura.CALENDAR} {google_lectura.TASKS}", "state": estado,
            "code_challenge": huella, "code_challenge_method": "S256",
            "access_type": "offline", "prompt": "consent",
        }))
        print("Acepta los dos permisos en el navegador. Para cancelar, pulsa Ctrl+C aquí.")
        while servidor.datos is None:
            servidor.handle_request()
    datos = servidor.datos
    if datos["state"] != estado or "code" not in datos:
        sys.exit(f"Google no dio el permiso ({datos.get('error', 'respuesta no válida')}).")
    sesion = google_lectura.usar_certificados_del_sistema(requests.Session())
    respuesta = sesion.post(google_lectura.URL_TOKEN, timeout=30, data={
        "client_id": cliente["client_id"], "client_secret": cliente["client_secret"], "code": datos["code"],
        "code_verifier": verificador, "grant_type": "authorization_code", "redirect_uri": direccion,
    })
    if not respuesta.ok:
        sys.exit(f"Google rechazó la autorización (error {respuesta.status_code}).")
    return respuesta.json()


def autorizar(ruta_json):
    # Pide el permiso y guarda google.toml junto al JSON. Devuelve la ruta del archivo.
    cliente = json.loads(ruta_json.read_text(encoding="utf-8")).get("installed")
    if not cliente:
        sys.exit("Ese JSON no es de un cliente de tipo «App de escritorio».")
    token = pedir_permiso(cliente)
    if not {google_lectura.CALENDAR, google_lectura.TASKS} <= set(token["scope"].split()):
        sys.exit("Falta un permiso. Repite el comando y marca las dos casillas, Calendar y Tasks.")
    acceso = {"client_id": cliente["client_id"], "client_secret": cliente["client_secret"],
              "refresh_token": token["refresh_token"]}
    ruta = ruta_json.with_name("google.toml")
    ruta.write_text("[google]\n" + "".join(f'{k} = "{v}"\n' for k, v in acceso.items()), encoding="utf-8")
    print(f"Autorización guardada en {ruta}")
    return ruta


def probar(ruta_toml):
    # Comprueba que se puede leer, sin mostrar nada de lo leído
    sesion = google_lectura.conectar(tomllib.loads(ruta_toml.read_text(encoding="utf-8"))["google"])
    pruebas = {"Google Calendar": google_lectura.probar_calendar, "Google Tasks": google_lectura.probar_tasks}
    bien = True
    for nombre, prueba in pruebas.items():
        try:
            prueba(sesion)
            print(f"{nombre}: LECTURA CORRECTA")
        except requests.HTTPError as error:
            bien = False
            codigo = error.response.status_code
            ayuda = " Revisa que su API esté activada y espera unos minutos." if codigo == 403 else ""
            print(f"{nombre}: NO SE PUDO LEER (error {codigo}).{ayuda}")
        except (GoogleAuthError, requests.RequestException) as error:
            bien = False
            print(f"{nombre}: NO SE PUDO LEER ({type(error).__name__}).")
    return bien


def main():
    if len(sys.argv) != 2:
        sys.exit("Escribe la ruta del archivo JSON entre comillas después de autorizar_google.py.")
    ruta = Path(sys.argv[1]).resolve()
    if not ruta.is_file():
        sys.exit(f"No encuentro el archivo: {ruta}")
    if ruta.is_relative_to(CARPETA_CODIGO):
        sys.exit("Guarda ese archivo fuera de la carpeta codigo, para que nunca llegue a GitHub.")
    sys.exit(0 if probar(ruta if ruta.suffix == ".toml" else autorizar(ruta)) else 1)


if __name__ == "__main__":
    main()
