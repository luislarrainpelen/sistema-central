"""Crea la estructura de carpetas de la bóveda (Fase 0, tarea 1).

Uso:  python crear_boveda.py
Lee "config.toml" (en la misma carpeta que este archivo).
Solo crea carpetas: nunca borra ni sobrescribe nada.
"""
import sys
import tomllib  # lector de archivos .toml incluido en Python 3.11+
from pathlib import Path

# Símbolos que pueden hacer fallar Obsidian móvil con sincronizadores (sección 4 del PDF)
SIMBOLOS_PROHIBIDOS = "#%"


def leer_config(ruta_config):
    # tomllib exige abrir el archivo en modo binario ("rb")
    with open(ruta_config, "rb") as archivo:
        return tomllib.load(archivo)


def validar_nombres(carpetas):
    # Revisa que ningún nombre contenga símbolos prohibidos
    for nombre in carpetas:
        if any(simbolo in nombre for simbolo in SIMBOLOS_PROHIBIDOS):
            sys.exit(f"Nombre no permitido (contiene # o %): {nombre}")


def validar_separacion(boveda, carpeta_codigo):
    # El código y la bóveda deben vivir en carpetas separadas
    if boveda == carpeta_codigo or carpeta_codigo in boveda.parents:
        sys.exit("La bóveda no puede estar dentro de la carpeta del código.")
    if boveda in carpeta_codigo.parents:
        sys.exit("El código no puede estar dentro de la bóveda.")


def crear_estructura(boveda, carpetas):
    # Crea cada carpeta; si ya existe, la deja como está (exist_ok=True)
    for nombre in carpetas:
        destino = boveda / nombre
        existia = destino.exists()
        destino.mkdir(parents=True, exist_ok=True)
        estado = "ya existía" if existia else "creada"
        print(f"{estado:11} {destino}")


def main():
    # Carpeta donde está este script (la del código)
    carpeta_codigo = Path(__file__).resolve().parent
    ruta_config = carpeta_codigo / "config.toml"

    if not ruta_config.exists():
        sys.exit("Falta config.toml: copia config.ejemplo.toml como config.toml y ajústalo.")

    config = leer_config(ruta_config)
    try:
        boveda = Path(config["rutas"]["boveda"]).resolve()
        carpetas = config["carpetas"]["estructura"]
    except KeyError as error:
        sys.exit(f"Falta esta clave en config.toml: {error}")

    validar_nombres(carpetas)
    validar_separacion(boveda, carpeta_codigo)
    crear_estructura(boveda, carpetas)
    print("Listo.")


if __name__ == "__main__":
    main()
