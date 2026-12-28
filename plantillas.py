"""Plantillas de «Crear nota» (Fase 4), iguales a los bloques de Nota.md. No escribe archivos.

Las propiedades opcionales quedan vacías para poder llenarlas después.
Los hábitos no están aquí: se crean en la página Hábitos.
"""

# Tipo: nombre del botón, carpeta de la bóveda y nombre de esa carpeta en la app
NOMBRES = {"proyecto": "Proyecto", "area": "Área", "lista": "Lista", "recurso": "Recurso"}
CARPETAS = {"proyecto": "Proyectos", "area": "Areas", "lista": "Listas", "recurso": "Recursos"}
TITULOS_CARPETA = {**CARPETAS, "area": "Áreas"}
CON_AREA = ("proyecto", "recurso")  # tipos que muestran las áreas disponibles

PLANTILLAS = {
    "proyecto": """---
tipo: proyecto
estado: activo
area: "[[]]"
proximo_paso: ""
actualizado: {fecha}
auto_ia: false
vence:
---
# {titulo}

## Resultado esperado

## Situación actual

## Decisiones

## Enlaces y recursos
""",
    "area": """---
tipo: area
estado: activa
actualizado: {fecha}
---
# {titulo}

## Propósito

## Qué significa mantenerla

## Enlaces útiles
""",
    "lista": """---
tipo: lista
estado: activa
actualizado: {fecha}
---
# {titulo}

""",
    "recurso": """---
tipo: recurso
actualizado: {fecha}
area: "[[]]"
fuente:
---
# {titulo}

## Idea central

## Para qué podría servir

## Relacionado
""",
}


def rellenar(tipo, titulo, hoy):
    # Plantilla del tipo con el título escrito y la fecha de hoy
    return PLANTILLAS[tipo].format(titulo=titulo, fecha=hoy.isoformat())
