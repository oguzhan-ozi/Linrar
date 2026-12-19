# Linrar

🌐 **Language / Dil / Langue / Idioma / Sprache / 语言 / 言語 / भाषा**: [English](README.md) | [Türkçe](README.tr.md) | [Français](README.fr.md) | [Español](README.es.md) | [Português](README.pt.md) | [Deutsch](README.de.md) | [中文](README.zh.md) | [日本語](README.ja.md) | [हिन्दी](README.hi.md)

Una alternativa moderna a WinRAR para Linux. **Linrar** es un gestor de archivos comprimidos nativo hecho con Python/GTK4 + libadwaita: cree, abra, pruebe, repare y extraiga archivos RAR, ZIP, 7Z, TAR y muchos otros formatos desde una única ventana limpia.

> Proyecto independiente, sin relación con RARLAB ni win.rar GmbH y sin su respaldo. RAR y WinRAR son marcas comerciales de sus respectivos propietarios. Linrar no contiene código de WinRAR: para crear archivos RAR usa la herramienta oficial de línea de comandos `rar` de RARLAB, que Linrar descarga de rarlab.com cuando usted lo solicita (no viene incluida).

<p align="center">
  <img src="docs/screenshot-main.png" width="300" alt="Ventana principal de Linrar: el contenido de un archivo RAR">
  <img src="docs/screenshot-add.png" width="300" alt="Diálogo «Añadir al archivo» de Linrar: nombre y parámetros del archivo">
</p>

## Características

- Abre y extrae RAR, ZIP, 7Z, TAR, GZ, BZ2, XZ, ZST, ISO, CAB, ARJ, LZH, JAR, Z, ZIPX, volúmenes divididos (`.001`, `.partN.rar`) y más
- Crea archivos RAR, 7Z, ZIP, TAR.GZ, TAR.XZ y TAR.ZST
- Navega por los archivos comprimidos como si fueran carpetas, añade ficheros arrastrando y soltando, busca por nombre en todas las carpetas de un archivo
- Diálogo «Nombre y parámetros del archivo» con las pestañas General, Avanzado, Ficheros, Fecha y Comentario: método de compresión, tamaño del diccionario, modo de actualización, división en volúmenes, archivo sólido, archivo autoextraíble (SFX), registro de recuperación, bloqueo, prueba tras comprimir, borrado de los ficheros tras comprimir, filtros por fichero y por fecha, comentario del archivo
- Contraseñas, con cifrado opcional de los nombres de fichero; los archivos cifrados piden la contraseña automáticamente
- Prueba, reparación, bloqueo, registro de recuperación, edición del comentario, renombrado y borrado de ficheros dentro de los archivos
- Compatibilidad con RAR en un clic: sin terminal, sin instalar nada más
- Asociaciones de archivos, accesos directos en el escritorio y en el menú de aplicaciones, menús contextuales de Nautilus y Dolphin
- 9 idiomas de interfaz (sigue el idioma del sistema, se puede elegir en la aplicación)
- Paquetes: `.deb`, `.rpm` y AppImage

## Requisitos

- Python 3.12 o posterior, PyGObject, GTK 4 y libadwaita 1.5 o posterior
- 7-Zip (`7z`) y bsdtar (libarchive)
- Opcional: la herramienta `rar` de RARLAB, solo para crear archivos RAR (Linrar la descarga por usted)

## Instalación

Descargue el paquete de su distribución desde la página de [Releases](https://github.com/oguzhan-ozi/Linrar/releases).

**Debian / Ubuntu / Mint**

```bash
sudo apt install ./linrar_1.0.0_all.deb
```

**Fedora / openSUSE / RHEL**

```bash
sudo dnf install ./linrar-1.0.0-1.noarch.rpm
```

**AppImage**

```bash
chmod +x Linrar-x86_64.AppImage
./Linrar-x86_64.AppImage   # usa python3, PyGObject, GTK 4, libadwaita, 7z y bsdtar del sistema
```

**Arch Linux** (dependencias para la AppImage o el código fuente)

```bash
sudo pacman -S python-gobject gtk4 libadwaita 7zip libarchive
```

**Ejecutar desde el código fuente**

```bash
git clone https://github.com/oguzhan-ozi/Linrar.git && cd Linrar
bin/linrar
```

## Uso

1. Abra **Linrar** desde el menú de aplicaciones (o ejecute `linrar`). Navegue por sus carpetas; haga doble clic en un archivo comprimido para abrirlo como una carpeta.
2. Seleccione ficheros y pulse **Añadir** (Alt+A). Elija el formato, la compresión y las demás opciones en las pestañas y pulse **Crear**.
3. Seleccione un archivo comprimido, o ficheros dentro de él, y pulse **Extraer** (Alt+E). **Probar** (Alt+T) comprueba si un archivo tiene errores.
4. Cambie el idioma de la interfaz en ☰ → **Ajustes** → **Idioma**.

`linrar --help` muestra las opciones de línea de comandos: `--extract-here`, `--extract-to-folder`, `--add` (las usan los menús contextuales) e `--install` (añade Linrar al menú de aplicaciones cuando se ejecuta desde el código fuente o la AppImage).

## Compatibilidad con RAR

Abrir, probar y extraer archivos RAR funciona siempre. Crear archivos RAR requiere la herramienta oficial `rar` de RARLAB, cuya licencia no permite incluirla en otros paquetes. Por eso Linrar la descarga de rarlab.com con un clic (**Ajustes → General → Compatibilidad con RAR**, o **Activar** en el diálogo «Añadir al archivo») en `~/.local/share/linrar/bin`: sin contraseña de root y sin terminal. Si `rar` ya está instalado en el sistema, Linrar lo usa. `rar` es shareware: se puede comprar una licencia en [rarlab.com](https://www.rarlab.com).

## Integración con el gestor de archivos

**Ajustes → Integración** es el equivalente del diálogo de configuración (Setup) de WinRAR:

- **Asociar con Linrar**: RAR, ZIP, 7Z, ARJ, BZ2, CAB, GZ, ISO, JAR, LZ, LZH, TAR, UUE, XZ, Z, ZIPX, ZST, 001
- **Interfaz**: acceso directo en el escritorio y entrada en el menú de aplicaciones
- **Integración con el shell**: *Extraer aquí*, *Extraer en una carpeta* y *Añadir al archivo* en el menú contextual de Nautilus y Dolphin, opcionalmente agrupados en un submenú «Linrar»

## Limitaciones

- Solo se pueden modificar archivos RAR, 7Z y ZIP (añadir, borrar, renombrar); los demás formatos son de solo lectura.
- Los registros de recuperación, el bloqueo, la reparación y los comentarios de archivo son funciones de RAR; los archivos autoextraíbles se pueden crear en RAR y 7Z.
- El análisis antivirus, la prueba de rendimiento, los temas y los favoritos de WinRAR no están implementados.
- La AppImage usa Python, GTK 4, libadwaita, 7-Zip y bsdtar del sistema (no los incluye).

## Licencia

MIT, consulte el archivo `LICENSE`.

© 2026 [Oğuzhan Arslan](https://github.com/oguzhan-ozi)
