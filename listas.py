"""Lectura del módulo Listas (Fase 2). Solo lee: no escribe archivos.

Una lista es una nota con tipo: lista. Cada elemento es una casilla
"- [ ] texto" o "- [x] texto". Las subcasillas van con sangría debajo de su
elemento, en un solo nivel (una sangría mayor también cuenta como subcasilla).
"""
import re

import navegador

LISTA_INICIAL = "Entrada y revision"
# Partes de una casilla: sangría, "- [", marca, "] ", texto y espacios finales
PATRON_CASILLA = re.compile(r"^(\s*)([-*+]\s+\[)(.)(\]\s+)(\S.*?)(\s*)$")
PATRON_ENLACE = re.compile(r"\[\[(?:[^\]|]*\|)?([^\]|]+)\]\]")


def leer_elementos(lineas):
    # Elementos principales de una lista, cada uno con sus subcasillas.
    # numero = posición entre todas las casillas; linea y fin = líneas que ocupa en la nota.
    elementos, actual, numero = [], None, 0
    for i, linea in enumerate(lineas):
        if not linea.strip():
            continue
        con_sangria = linea[0].isspace()
        casilla = PATRON_CASILLA.match(linea)
        if casilla:
            elemento = {"numero": numero, "linea": i, "fin": i + 1, "texto": casilla[5],
                        "hecho": casilla[3] != " ", "sangria": casilla[1], "subcasillas": []}
            numero += 1
            elemento["principal"] = actual is None or not con_sangria
            if elemento["principal"]:
                elementos.append(elemento)
                actual = elemento
            else:
                actual["subcasillas"].append(elemento)
        elif not con_sangria:
            actual = None  # un título o texto normal cierra el elemento
        if actual:
            actual["fin"] = i + 1
    return elementos


def completado(elemento):
    # Un elemento está completo cuando él y todas sus subcasillas están marcados
    return elemento["hecho"] and all(s["hecho"] for s in elemento["subcasillas"])


def leer_listas(notas):
    # Filtra las notas con tipo: lista y separa sus elementos pendientes y completados
    listas = []
    for nota in notas:
        p = nota["propiedades"]
        if p.get("tipo") != "lista":
            continue
        elementos = leer_elementos(nota["cuerpo"].split("\n"))
        listas.append({
            "nombre": nota["nombre"],  # nombre del archivo: identifica la lista
            "titulo": navegador.titulo_y_contenido(nota)[0],  # el que se muestra, con tildes y ñ
            "ruta": nota["ruta"],
            "actualizado": p.get("actualizado"),
            "pendientes": [e for e in elementos if not completado(e)],
            "completados": [e for e in elementos if completado(e)],
        })
    return sorted(listas, key=lambda lista: navegador.sin_tildes(lista["titulo"]))


def texto_visible(texto):
    # "[[Nota|alias]]" -> "alias"; "[[Nota]]" -> "Nota"
    return PATRON_ENLACE.sub(r"\1", texto)
