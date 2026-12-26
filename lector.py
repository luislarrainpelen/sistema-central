"""Lector de la bóveda (Fase 1). Solo lee: nunca crea, edita ni borra archivos.

Uso de prueba (desde la carpeta codigo):
    ..\\.venv\\Scripts\\python.exe lector.py
Lee "config.toml" (en la misma carpeta que este archivo) y recorre solo
las carpetas de la clave [carpetas] datos. La raíz de la bóveda se ignora.
"""
import sys
import tomllib  # lector de archivos .toml incluido en Python 3.11+
from datetime import date, datetime
from pathlib import Path

import yaml  # pyyaml, para leer el encabezado de cada nota

CARPETA_CODIGO = Path(__file__).resolve().parent
MARCA_CONFLICTO = ".sync-conflict"  # copias que crea Syncthing en un conflicto


def cargar_config(ruta_config=CARPETA_CODIGO / "config.toml"):
    # tomllib exige abrir el archivo en modo binario ("rb")
    if not ruta_config.exists():
        sys.exit("Falta config.toml: copia config.ejemplo.toml como config.toml y ajústalo.")
    with open(ruta_config, "rb") as archivo:
        return tomllib.load(archivo)


def listar_notas(boveda, carpetas_datos):
    # Recorre solo las carpetas de datos (y sus subcarpetas).
    # Devuelve dos listas: notas normales y copias de conflicto de Syncthing.
    notas, conflictos = [], []
    for nombre in carpetas_datos:
        carpeta = boveda / nombre
        if not carpeta.is_dir():
            continue  # una carpeta vacía o que aún no existe no es un error
        for ruta in sorted(carpeta.rglob("*.md")):
            if MARCA_CONFLICTO in ruta.name:
                conflictos.append(ruta)
            else:
                notas.append(ruta)
    return notas, conflictos


def separar_encabezado(texto):
    # El encabezado YAML va entre dos líneas "---" al inicio de la nota.
    # Devuelve (encabezado, cuerpo); si no hay encabezado, encabezado = None.
    lineas = texto.splitlines()
    if not lineas or lineas[0].strip() != "---":
        return None, texto
    for i in range(1, len(lineas)):
        if lineas[i].strip() == "---":
            return "\n".join(lineas[1:i]), "\n".join(lineas[i + 1:])
    raise ValueError("el encabezado no tiene la línea de cierre '---'")


def leer_nota(ruta):
    # Lee una nota y devuelve su nombre, propiedades y cuerpo.
    # Lanza un error si el encabezado está mal escrito.
    texto = ruta.read_text(encoding="utf-8-sig")  # utf-8-sig tolera la marca BOM
    encabezado, cuerpo = separar_encabezado(texto)
    propiedades = yaml.safe_load(encabezado) if encabezado else {}
    if propiedades is None:
        propiedades = {}  # encabezado vacío
    if not isinstance(propiedades, dict):
        raise ValueError("el encabezado no tiene el formato 'propiedad: valor'")
    return {"ruta": ruta, "nombre": ruta.stem, "propiedades": propiedades, "cuerpo": cuerpo}


def leer_boveda(boveda, carpetas_datos):
    # Lee todas las notas de las carpetas de datos.
    # Devuelve (notas, errores, conflictos); errores = lista de (ruta, mensaje).
    rutas, conflictos = listar_notas(boveda, carpetas_datos)
    notas, errores = [], []
    for ruta in rutas:
        try:
            notas.append(leer_nota(ruta))
        except (yaml.YAMLError, ValueError, UnicodeDecodeError) as error:
            errores.append((ruta, str(error).splitlines()[0]))
    return notas, errores, conflictos


def limpiar_enlace(valor):
    # "[[Organizacion personal]]" -> "Organizacion personal" (también quita el alias |)
    if isinstance(valor, str) and valor.startswith("[[") and valor.endswith("]]"):
        return valor[2:-2].split("|")[0]
    return valor


def proyectos_activos(notas):
    # Filtra los proyectos con estado: activo y arma un resumen de cada uno.
    proyectos = []
    for nota in notas:
        p = nota["propiedades"]
        if p.get("tipo") != "proyecto" or p.get("estado") != "activo":
            continue
        avisos = [] if p.get("proximo_paso") else ["sin próximo paso"]
        proyectos.append({
            "nombre": nota["nombre"],
            "estado": p.get("estado"),
            "area": limpiar_enlace(p.get("area")),
            "proximo_paso": p.get("proximo_paso"),
            "actualizado": p.get("actualizado"),
            "vence": p.get("vence"),
            "avisos": avisos,
        })
    return sorted(proyectos, key=lambda proyecto: proyecto["nombre"].lower())


def proyectos_que_vencen(proyectos, hoy, dias=7):
    # Proyectos atrasados, de hoy y de los próximos días, del más atrasado al más lejano.
    # Devuelve (vencen, invalidos); a cada uno de vencen le agrega "faltan" (días, negativo = atrasado).
    vencen, invalidos = [], []
    for p in proyectos:
        vence = p["vence"]
        if vence is None or vence == "":
            continue  # vence es opcional
        if isinstance(vence, datetime):
            vence = vence.date()  # fecha escrita con hora
        if not isinstance(vence, date):
            invalidos.append(p)
            continue
        faltan = (vence - hoy).days
        if faltan <= dias:
            vencen.append({**p, "faltan": faltan})
    return sorted(vencen, key=lambda p: p["faltan"]), invalidos


def fecha_texto(fecha):
    # Muestra una fecha como DD/MM/AAAA; si no es fecha, la deja como texto
    if hasattr(fecha, "strftime"):
        return fecha.strftime("%d/%m/%Y")
    return "" if fecha is None else str(fecha)


def main():
    # Prueba por consola: imprime los proyectos activos, errores y conflictos
    config = cargar_config()
    boveda = Path(config["rutas"]["boveda"])
    if not boveda.is_dir():
        sys.exit(f"No encuentro la bóveda: {boveda}")

    notas, errores, conflictos = leer_boveda(boveda, config["carpetas"]["datos"])
    print(f"Notas leídas: {len(notas)}\n")

    print("PROYECTOS ACTIVOS")
    for p in proyectos_activos(notas):
        print(f"- {p['nombre']} | área: {p['area'] or '—'}")
        print(f"  próximo paso: {p['proximo_paso'] or '—'}")
        print(f"  actualizado: {fecha_texto(p['actualizado'])}  vence: {fecha_texto(p['vence'])}")
        for aviso in p["avisos"]:
            print(f"  AVISO: {aviso}")

    if errores:
        print("\nNOTAS CON ERRORES (se saltaron)")
        for ruta, mensaje in errores:
            print(f"- {ruta.relative_to(boveda)}: {mensaje}")

    if conflictos:
        print("\nAVISO: conflictos de Syncthing por resolver")
        for ruta in conflictos:
            print(f"- {ruta.relative_to(boveda)}")


if __name__ == "__main__":
    main()
