# Publicar el APK · Releasing the Android app

El APK lo compila GitHub Actions (`.github/workflows/android.yml`). No hace falta Android Studio.

## Una sola vez: la llave de firma

Android solo acepta actualizaciones firmadas con la **misma llave** que la primera versión. Si se pierde, los usuarios tendrían que desinstalar la app para recibir actualizaciones. Guárdala bien.

1. En tu PC, dentro de la carpeta del proyecto:
   ```
   python -m pip install cryptography
   python scripts/make_signing_key.py
   ```
   Te pide una contraseña nueva (no es la de TIDAL ni la de Google: la inventas tú). Crea `scripts/vibedeck-signing.p12` y `scripts/vibedeck-signing.b64.txt`. Ninguno de los dos se sube al repo: están en el `.gitignore`.
2. En GitHub: repo → **Settings → Secrets and variables → Actions → New repository secret**, y crea:
   - `VD_KEYSTORE_B64`: pega todo el contenido de `vibedeck-signing.b64.txt`
   - `VD_KEYSTORE_PASSWORD`: la contraseña que elegiste
   - `VD_KEY_ALIAS`: `vibedeck`
3. Borra `vibedeck-signing.b64.txt` y guarda una copia de `vibedeck-signing.p12` y su contraseña en un lugar seguro (gestor de contraseñas + respaldo).

## Probar una compilación

GitHub → **Actions → Android APK → Run workflow**. Al terminar, el APK queda en *Artifacts* de esa ejecución. Sin los secrets sale un APK de prueba (debug); con los secrets sale firmado.

## Publicar una versión

1. Sube el número de versión en `android/app/build.gradle.kts` (`versionCode` +1 y `versionName`) y en `vibedeck/__init__.py`.
2. Crea un tag con esa versión, por ejemplo `v0.4.0` (GitHub → Releases → *Draft a new release* → *Choose a tag* → escribe `v0.4.0` → *Create new tag* → *Publish*). El workflow compila el APK firmado y lo adjunta al Release.
3. Obtainium lo detecta solo en los dispositivos que ya tienen VibeDeck.

---

*English:* run `scripts/make_signing_key.py` once, add the `VD_KEYSTORE_B64`, `VD_KEYSTORE_PASSWORD` and `VD_KEY_ALIAS` repository secrets, then push a `vX.Y.Z` tag. The workflow builds a signed APK and attaches it to the GitHub Release. Keep the `.p12` file and its password safe: updates must be signed with the same key.
