# Cómo funciona

Este sistema une tus notas, proyectos, hábitos y listas en archivos que controlas tú, y los muestra en una app sencilla. Esta guía explica las partes y dónde queda cada dato. Para instalarlo, sigue [como_se_instala.md](como_se_instala.md).

## La idea

- **Tus notas son archivos.** Todo se guarda como texto Markdown en una carpeta tuya, la **bóveda**, que se abre con [Obsidian](https://obsidian.md). Si dejas de usar la app, tus notas siguen ahí.
- **Cada dato vive en un solo lugar.** Proyectos, hábitos y listas están en la bóveda; los eventos, en Google Calendar, y las tareas con fecha, en Google Tasks.
- **Se ve solo lo que importa ahora.** Cada proyecto activo muestra su próximo paso.
- **Sin costo.** Funciona con programas y planes gratuitos.

## Las partes

| Parte | Para qué sirve | ¿Obligatoria? |
|---|---|---|
| Bóveda + Obsidian | Guardar y escribir las notas | Sí |
| App en el PC | Ver y manejar proyectos, hábitos, listas y notas | Sí |
| Google Calendar y Tasks | Ver los eventos y tareas del día en la app | No |
| Google Drive | Respaldar la bóveda; la versión web la lee desde ahí | No |
| Syncthing | Llevar la bóveda a Obsidian en el teléfono | No |
| Versión web | Usar la app desde el teléfono | No |

Puedes empezar solo con las dos primeras y sumar el resto después.

## Tres formas de usarlo

1. **Solo en el computador.** Nada sale de tu equipo, salvo que conectes Google. No tienes respaldo automático: copia tu bóveda con frecuencia.
2. **Computador y respaldo.** Google Drive para escritorio guarda una copia de la bóveda. No edites esa copia a mano desde la web de Drive.
3. **Computador y teléfono.** Son dos piezas independientes:
   - **Obsidian en el teléfono**, con Syncthing, para leer y escribir notas.
   - **La versión web de la app**, que lee Google Drive, para ver tu día, marcar hábitos y usar listas.

[Obsidian Sync](https://obsidian.md/sync), de pago, es otra forma de tener la bóveda en el teléfono. No está probada con esta app.

```text
Teléfono (Obsidian) <-- Syncthing --> Bóveda en el PC <--> App del PC
                                           |
                                      Google Drive <--> Versión web (teléfono)
```

## Las carpetas de la bóveda

| Carpeta | Qué guardas |
|---|---|
| `Proyectos/` | Algo con un resultado concreto. Un archivo por proyecto |
| `Areas/` | Responsabilidades continuas, como casa o salud |
| `Habitos/` | Un archivo por hábito, con las fechas cumplidas |
| `Listas/` | Listas con casillas, sin fecha |
| `Recursos/` | Información que podría servirte después |
| `ia/` | Vacía al empezar. Opcional: instrucciones y contexto para darle a una IA, si algún día usas una |
| `privado/` | Vacía al empezar. Notas personales que la app no lee; ábrelas en Obsidian |

`crear_boveda.py` crea estas carpetas y una nota de ejemplo de cada tipo, para que veas el formato. Edita o borra los ejemplos cuando quieras.

- [Nota.md](Nota.md) explica el formato exacto de cada tipo de nota.
- [Reglas_boveda.md](Reglas_boveda.md) explica cómo organizarlas y revisarlas.

## Qué puedes hacer en cada lugar

| Acción | App del PC | Versión web |
|---|---|---|
| Ver proyectos, hábitos, listas y notas | Sí | Sí |
| Ver la Agenda y Google Tasks | Sí | Sí |
| Marcar hábitos (hoy o ayer) | Sí | Sí |
| Marcar, desmarcar y agregar en listas | Sí | Sí |
| Editar y borrar elementos de listas | Sí | No |
| Crear, editar y eliminar hábitos | Sí | No |
| Crear y editar otras notas | Sí | No |

## Privacidad

- **Tus notas no están en el código.** La bóveda vive en otra carpeta y nunca se sube a GitHub.
- **La app usa solo las carpetas que indicas.** `datos` son las que lee y `escritura` las que puede cambiar. `privado/` queda fuera.
- **Tus rutas y claves van aparte.** Las del PC, en `config.toml` y `google.toml`; las de la versión web, en los Secrets de Streamlit. Ninguna va en Git.
- **Google Calendar y Tasks son de solo lectura.** La app no puede crear ni cambiar nada ahí.
- **La versión web pide entrar con Google** y solo acepta el correo que configuraste. Al usarla, las notas de las carpetas que compartas pasan por los servidores de Google y de Streamlit.
- **No guardes contraseñas ni claves en tus notas.**

La app no usa IA. Los enlaces a Gemini y Claude solo abren esos sitios, sin enviarles datos.
