# Versión para el teléfono

Esta guía publica la app en Streamlit Community Cloud para verla, marcar hábitos, usar tus listas y leer tus notas desde el teléfono. Es opcional: la app del PC funciona sin nada de esto.

Los nombres de los botones de Google, GitHub y Streamlit pueden cambiar. Pasos probados en diciembre de 2026.

**Antes de empezar**

- La app debe funcionar en tu PC y tu bóveda debe estar sincronizada con Google Drive.
- Necesitas tu propia copia de este repositorio en GitHub (un *fork*).
- Guarda las claves fuera del repositorio y de Drive. No las pegues en chats ni en *issues*.
- Al publicar, tus notas pasan por los servidores de Streamlit. Comparte solo las carpetas que quieras ver ahí.

## 1. Google Cloud: acceso a Drive

1. Crea un proyecto en [Google Cloud](https://console.cloud.google.com), o elige uno que ya tengas.
2. Activa la **API de Google Drive** en ese mismo proyecto. Sin esto, la lectura falla con un error 403. Puede tardar unos minutos.
3. En **IAM y administración → Cuentas de servicio**, crea una cuenta nueva **sin roles**.
4. Haz clic en el correo de esa cuenta y entra en **Claves → Agregar clave → Crear clave nueva → JSON**. El archivo se descarga una sola vez.

## 2. Drive: compartir las carpetas

1. En Drive, busca la carpeta de tu bóveda. Si la respaldas desde el PC, está en **Ordenadores**.
2. Comparte con el correo de la cuenta de servicio, sin notificar:
   - `Proyectos`, `Areas` y `Recursos` como **Lector**. Las notas se editan en el PC o en Obsidian.
   - `Habitos` como **Editor**, o como **Lector** si no quieres marcar hábitos desde el teléfono.
   - `Listas` como **Editor**, o como **Lector** si solo quieres verlas.
3. No compartas la bóveda completa ni carpetas privadas.

## 3. GitHub: tu repositorio

- Streamlit permite [una sola app privada a la vez](https://docs.streamlit.io/deploy/streamlit-community-cloud/share-your-app). Un *fork* público no usa ese lugar.
- Los commits muestran tu correo. GitHub ofrece un [correo anónimo](https://docs.github.com/en/account-and-profile/setting-up-and-managing-your-personal-account-on-github/managing-email-preferences/setting-your-commit-email-address), y conviene configurarlo antes del primer commit.
- `secrets.ejemplo.toml` es solo una plantilla. No escribas tus claves ahí.

## 4. Streamlit: publicar sin Secrets

1. En [share.streamlit.io](https://share.streamlit.io), pulsa **Create app** y elige tu repositorio, la rama `main` y el archivo `app.py`. Si la rama no aparece, escríbela a mano.
2. En **App URL**, elige un nombre que no diga nada personal.
3. En **Advanced settings**, elige Python **3.14** y deja los Secrets vacíos. Para cambiar la versión de Python después hay que borrar la app y publicarla otra vez.
4. Pulsa **Deploy**. Es normal que diga «No pude leer la bóveda», porque faltan los Secrets. Copia la dirección de la app.

## 5. Google Cloud: login

1. En [Google Auth Platform](https://console.cloud.google.com/auth/overview), en el mismo proyecto, completa el nombre de la app y tu correo, con audiencia **Externa**.
2. En **Audiencia**, deja el estado en **Prueba** y agrega tu correo como único usuario de prueba.
3. En **Clientes**, crea uno de tipo **Aplicación web**.
4. En **URI de redireccionamiento autorizados**, escribe `https://TU-APP.streamlit.app/oauth2callback`.
5. Copia el ID y el secreto del cliente al crearlo. Si pierdes el secreto, puedes agregar otro.

## 6. Streamlit: Secrets

1. Genera el `cookie_secret`:

   ```powershell
   python -c "import secrets; print(secrets.token_hex(32))"
   ```

2. Abre [secrets.ejemplo.toml](../secrets.ejemplo.toml), copia todo su contenido y pégalo en **Settings → Secrets** de tu app. Cambia los valores ahí, nunca en el archivo. Escribe cada valor entre comillas, sin coma al final:

   | Sección | De dónde sale |
   |---|---|
   | `[web]` | Lo escribes tú. `correo` es la única cuenta que puede entrar. `zona` es tu zona horaria, por ejemplo `America/Santiago`; busca la tuya en la columna «TZ identifier» de [esta lista](https://en.wikipedia.org/wiki/List_of_tz_database_time_zones). `datos` son las carpetas que se leen y `escritura` las que se pueden cambiar. Sin `escritura`, la web es solo para ver. |
   | `[auth]` | `client_id` y `client_secret` son los del cliente del paso 5. `redirect_uri` debe ser idéntico al que pusiste en Google. `cookie_secret` es el texto que acabas de generar. `server_metadata_url` no se cambia. |
   | `[cuenta_servicio]` | Del JSON del paso 1. Cada campo tiene el mismo nombre en los dos archivos. Copia `private_key` completa, con sus `\n`. |
   | `[google]` | Opcional. Sale de [google.md](google.md). Si no lo usas, borra esa sección. |

`client_id` aparece dos veces, con valores distintos: el de `[auth]` termina en `.apps.googleusercontent.com` y el de `[cuenta_servicio]` es un número.

## 7. Comprobar

1. En una ventana de incógnito solo debe aparecer «Entrar con Google».
2. Con tu cuenta debes ver Proyectos, Hábitos, Listas y Notas, sin las opciones de crear, editar ni eliminar.
3. Al marcar un hábito, la fecha debe aparecer en su nota. Al marcar o agregar un elemento en Listas, el cambio debe aparecer en la nota de esa lista.
4. Cuando todo funcione, borra de tu PC los JSON y cualquier copia de los Secrets.

## Si ya tenías la app publicada

- **Zona horaria:** agrega `zona = "America/Santiago"`, o la tuya, en `[web]` de los Secrets **antes** de actualizar el código. Sin ella, la app muestra un aviso y no abre.
- **Listas:** comparte la carpeta `Listas` con la cuenta de servicio (paso 2) y suma `"Listas"` a `datos` y a `escritura` en los Secrets (paso 6).
- **Notas:** comparte `Areas` y `Recursos` como **Lector** (paso 2) y suma `"Areas"` y `"Recursos"` solo a `datos` (paso 6).

## Ten en cuenta

- **Los cambios no son inmediatos en Obsidian.** Lo que marcas o agregas se escribe en Drive y llega a Obsidian cuando tu PC está encendido y sincroniza. No edites esa misma nota mientras tanto, para evitar conflictos.
- La app vuelve a leer las notas, Calendar y Tasks cada 5 minutos, o al pulsar «Actualizar».
- «Hoy» se calcula con la `zona` de los Secrets. Si viajas o te mudas, cámbiala ahí.
- Si aparece «No pude leer las notas de Drive» después de subir código, reinicia la app con **Reboot** en share.streamlit.io. Si sigue igual, el motivo está en **Manage app**, en la línea que empieza con `Error al leer Drive:`.
- Revisa cualquier cambio ajeno antes de aceptarlo: lo que entra en la rama publicada se ejecuta con acceso a tus Secrets.
