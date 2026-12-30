# Cómo se instala

Esta guía instala tu propia copia del sistema desde cero, con tus notas y tus cuentas. Para entender antes las partes, lee [como_funciona.md](como_funciona.md).

Está probada en Windows y Android. Los nombres de los botones pueden cambiar.

## Elige hasta dónde llegar

| Parte | Qué consigues | Cuentas que necesitas |
|---|---|---|
| 1. App en el PC | El sistema completo en tu computador | Ninguna |
| 2. Respaldo en Drive | Una copia de tus notas en la nube | Google |
| 3. Obsidian en el teléfono | Leer y escribir notas en el teléfono | Ninguna |
| 4. App en el teléfono | Ver tu día, marcar hábitos y usar listas | Google, GitHub y Streamlit |
| 5. Google Calendar y Tasks | Ver tus eventos y tareas en la app | Google |

Solo la parte 1 es obligatoria. La 4 necesita la 2. Haz una parte a la vez y comprueba que funciona antes de seguir. Todas las cuentas pueden ser gratuitas.

## Parte 1. App en el PC

### Programas

1. Instala [Obsidian](https://obsidian.md/download) y [Git](https://git-scm.com/download/win).
2. Instala el [gestor de Python](https://www.python.org/downloads/windows/) («Python install manager»). Después abre **PowerShell** desde el menú Inicio y escribe:

   ```powershell
   py install 3.14
   ```

### Carpetas

Crea dos carpetas separadas, fuera de Google Drive. Por ejemplo:

```text
D:\Notas\mi_boveda       tu bóveda: aquí van tus notas
D:\Sistema               aquí va el código
```

Puedes usar otro disco u otros nombres; cambia las rutas en los pasos que siguen.

### Código

1. En PowerShell, entra en la carpeta del código y descárgalo:

   ```powershell
   cd D:\Sistema
   git clone https://github.com/luislarrainpelen/sistema-central.git codigo
   ```

2. Crea el entorno de Python e instala lo que usa la app. Puede tardar unos minutos:

   ```powershell
   py -V:3.14 -m venv .venv
   .venv\Scripts\python.exe -m pip install -r codigo\requirements.txt
   ```

### Tu configuración (se llena a mano)

1. Entra en `codigo` y crea tu archivo de configuración a partir de la plantilla:

   ```powershell
   cd codigo
   Copy-Item config.ejemplo.toml config.toml
   notepad config.toml
   ```

2. En el Bloc de notas, busca la línea que empieza con `boveda` y escribe la ruta de tu bóveda **entre comillas simples**:

   ```toml
   boveda = 'D:\Notas\mi_boveda'
   ```

3. Guarda y cierra. No hace falta cambiar nada más.

### Bóveda

1. Crea las carpetas y las notas de ejemplo:

   ```powershell
   ..\.venv\Scripts\python.exe crear_boveda.py
   ```

   No reemplaza notas que ya existan. Si lo ejecutas otra vez, vuelve a crear los ejemplos que hayas borrado.

2. Copia `Nota.md` y `Reglas_boveda.md`, que están en `codigo\docs`, a la carpeta principal de tu bóveda. La app no los necesita: son tu guía para escribir notas.
3. Abre Obsidian, elige **Abrir carpeta como bóveda** y selecciona tu bóveda.

`ia/` y `privado/` empiezan vacías. `ia/` es opcional, para guardar instrucciones si algún día usas una IA. `privado/` es para notas personales que la app no lee.

### Abrir la app

Desde la carpeta `codigo`:

```powershell
..\.venv\Scripts\python.exe -m streamlit run app.py
```

Se abre en tu navegador. **Comprueba** que en Proyectos aparece «Pintar la cocina» y que puedes marcar el hábito de ejemplo. Para cerrarla, pulsa `Ctrl+C` en PowerShell.

Las otras veces, abre PowerShell y escribe `cd D:\Sistema\codigo` antes de ese comando.

## Parte 2. Respaldo en Google Drive

1. Instala [Google Drive para ordenadores](https://support.google.com/drive/answer/10838124?hl=es) y entra con tu cuenta de Google.
2. En sus **Preferencias**, busca las carpetas de tu ordenador, agrega la carpeta de tu bóveda y elige **Sincronizar con Google Drive**.
3. Espera a que termine. **Comprueba** en [drive.google.com](https://drive.google.com), en **Ordenadores**, que aparece tu bóveda.

No edites ni borres esa copia desde la web de Drive: los cambios bajan a tu PC.

## Parte 3. Obsidian en el teléfono (Android)

Syncthing copia la bóveda directamente entre tu PC y tu teléfono. **No usa cuentas ni guarda tus notas en la nube:** cada equipo tiene un identificador propio, y solo se conectan los equipos que tú aceptas en ambos lados.

1. **En el PC**, instala [Syncthing Windows Setup](https://github.com/Bill-Stewart/SyncthingWindowsSetup/releases/latest) para el usuario actual, con inicio automático. Al abrir Syncthing, su panel aparece en el navegador.
2. **En el teléfono**, instala Obsidian desde Google Play y [Syncthing-Fork](https://f-droid.org/packages/com.github.catfriend1.syncthingfork) desde F-Droid. Dale los permisos de archivos que pida.
3. Conecta los dos equipos al mismo Wi-Fi.
4. En el PC, abre **Acciones → Mostrar ID**. En Syncthing-Fork, agrega un dispositivo y escanea ese código QR.
5. En el PC, acepta el teléfono cuando aparezca el aviso.
6. En el PC, agrega la carpeta de tu bóveda y, en **Compartir**, marca tu teléfono.
7. En el teléfono, acepta la carpeta y elige dónde guardarla. Espera a que diga que está actualizada.
8. En Obsidian del teléfono, elige **Abrir carpeta como bóveda** y selecciona esa carpeta.

**Comprueba** cambiando una nota en el teléfono: debe aparecer en el PC, y al revés.

Para el día a día:

- Los cambios viajan cuando los dos equipos están encendidos, conectados y con Syncthing abierto. Basta con una vez al día.
- No edites la misma nota en los dos equipos antes de que sincronicen. Si pasa, se crea una copia con `sync-conflict` en el nombre; [Reglas_boveda.md](Reglas_boveda.md), sección 7, explica cómo resolverlo.

Obsidian Sync, de pago, es otra opción. No está probada con esta app. Si la eliges, no la uses junto con Syncthing.

## Parte 4. App en el teléfono

Publicas **tu propia** versión web, con tu dirección, tus claves y acceso solo para tu correo. Lee tus notas desde Drive, así que necesitas la parte 2. No depende de Syncthing.

1. Crea una cuenta en [GitHub](https://github.com) y haz un *fork* de [este repositorio](https://github.com/luislarrainpelen/sistema-central): botón **Fork → Create fork**. Es tu copia del código en GitHub.
2. Sigue [app_telefono.md](app_telefono.md). Ahí se explica qué poner en cada línea de los Secrets.
3. Abre la dirección de tu app en el teléfono y agrégala a la pantalla de inicio desde el menú del navegador.

Tu *fork* es público, pero solo contiene código. No pongas en él notas, claves ni tu `config.toml`.

## Parte 5. Google Calendar y Tasks

Sigue [google.md](google.md). Funciona en el PC y en el teléfono, y es de solo lectura.

## Lo que se llena a mano

| Archivo | Dónde está | Qué pones | ¿Va a GitHub? |
|---|---|---|---|
| `config.toml` | En `codigo`, en tu PC | La ruta de tu bóveda y, si usas Google, la de `google.toml` | No |
| `google.toml` | En tu PC, fuera de `codigo` y de la bóveda | Nada: lo crea `autorizar_google.py` | No |
| Secrets | En la configuración de tu app en Streamlit | Tu correo, tu zona horaria y tus claves | No |

`config.ejemplo.toml` y `secrets.ejemplo.toml` son solo plantillas: no escribas tus datos en ellas.

## Cómo actualizar

No hay que instalar de nuevo. Los cambios tampoco llegan solos: tú decides cuándo traerlos. Tus notas, `config.toml` y Secrets no cambian.

**En el PC**, cierra la app y escribe:

```powershell
cd D:\Sistema\codigo
git pull
..\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

**En el teléfono:**

1. Lee «Si ya tenías la app publicada» en [app_telefono.md](app_telefono.md), por si hay que agregar algo a los Secrets.
2. En tu *fork* de GitHub, pulsa **Sync fork → Update branch**. Streamlit actualiza tu app sola. Si muestra un error, usa **Reboot** en share.streamlit.io.

Si modificaste el código, `git pull` o **Sync fork** pueden avisar de un conflicto. No descartes tus cambios sin guardarlos antes.

## Si algo falla

| Mensaje | Qué revisar |
|---|---|
| `py` no se reconoce | Instala el gestor de Python y abre PowerShell otra vez |
| «Falta config.toml» | Copia la plantilla dentro de `codigo` |
| «No pude leer la bóveda» | La ruta de `boveda` en `config.toml` y sus comillas simples |
| «Notas por revisar» | El encabezado de esa nota; compáralo con [Nota.md](Nota.md) |
| «Revisa la zona horaria» | La línea `zona` en los Secrets |
| «No pude leer las notas de Drive» | Las carpetas compartidas y los Secrets, en [app_telefono.md](app_telefono.md) |
