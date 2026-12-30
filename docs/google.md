# Eventos y tareas de Google

Esta guía conecta la app con Google Calendar y Google Tasks para ver la Agenda en «Hoy» y tus tareas en «Listas». Es opcional y de **solo lectura**: los eventos y las tareas se crean y se completan en Google.

Los nombres de los botones de Google pueden cambiar. Pasos probados en diciembre de 2026.

## 1. Google Cloud: proyecto y cliente

1. Abre el [modo Personal](https://console.cloud.google.com/auth/overview/personal) con la misma cuenta de tu Calendar y Tasks. Solo esa cuenta podrá autorizar la app.
2. Crea un proyecto nuevo. El modo Personal no se puede cambiar después. Evita que la autorización venza a los 7 días, como pasa en modo Prueba.
3. Elige **App de escritorio** (*Desktop app*) y no marques la opción de agente de IA.
4. Descarga el JSON antes de cerrar la ventana y guárdalo fuera del repositorio, de Drive y de tu bóveda.
5. En ese mismo proyecto, activa [Google Calendar API](https://console.cloud.google.com/apis/library/calendar-json.googleapis.com) y [Google Tasks API](https://console.cloud.google.com/apis/library/tasks.googleapis.com).

## 2. Autorizar

Desde la carpeta `codigo`:

```powershell
..\.venv\Scripts\python.exe autorizar_google.py "RUTA\DEL\ARCHIVO.json"
```

Acepta los dos permisos en el navegador. Debe decir «LECTURA CORRECTA» para Calendar y para Tasks. El comando crea `google.toml` junto al JSON. Ese archivo es una clave: no lo compartas ni lo subas a Git.

## 3. PC

Abre `config.toml` con el Bloc de notas. Al final están estas dos líneas con un `#` delante (si no están, agrégalas). Quita los `#` y escribe la ruta de tu `google.toml` entre comillas simples. Guarda y vuelve a abrir la app:

```toml
[google]
acceso = 'D:\Ruta\a\google.toml'
```

## 4. Teléfono

Abre `google.toml` con el Bloc de notas y copia todo. En los Secrets de tu app en Streamlit, pégalo en lugar de la sección `[google]` de ejemplo. Debe quedar una sola sección `[google]`.

## Ten en cuenta

- Se leen el calendario principal y todas las listas de Tasks. Se actualizan cada 5 minutos.
- Google entrega solo la fecha de una tarea, no su hora. Lo que deba verse con hora tiene que ser un evento.
- Para quitar el acceso, elimina la app en las [conexiones de tu cuenta de Google](https://myaccount.google.com/connections).
