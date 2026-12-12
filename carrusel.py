"""Persistencia de imágenes del carrusel, independiente de SQLite."""
import hashlib
import json
import os
import re
import shutil
from pathlib import Path
from uuid import uuid4

from PIL import Image

ORIGINALES = tuple(f"carr{i}.JPG" for i in range(1, 8)) + ("carr8.jpg",)
FORMATOS = {"JPEG": "jpg", "PNG": "png", "GIF": "gif", "WEBP": "webp"}
MAX_BYTES = 10 * 1024 * 1024
MAX_PIXELES = 40_000_000
NOMBRE = re.compile(r"(?:carr[1-7]\.JPG|carr8\.jpg|[0-9a-f]{32}\.(?:jpg|png|gif|webp))")
MANIFIESTO = "imagenes.json"


def escribir_manifiesto(carpeta, nombres):
    temporal = carpeta / (uuid4().hex + ".tmp")
    try:
        temporal.write_text(json.dumps(nombres, ensure_ascii=False, indent=2), encoding="utf-8")
        os.replace(temporal, carpeta / MANIFIESTO)
    finally:
        temporal.unlink(missing_ok=True)


def inicializar_carrusel(carpeta, static_folder):
    carpeta = Path(carpeta)
    carpeta.mkdir(parents=True, exist_ok=True)
    if (carpeta / MANIFIESTO).exists():
        return
    if any(carpeta.iterdir()):
        raise ValueError("La carpeta del carrusel no tiene un manifiesto válido.")
    try:
        for nombre in ORIGINALES:
            shutil.copy2(Path(static_folder) / "css" / nombre, carpeta / nombre)
        escribir_manifiesto(carpeta, list(ORIGINALES))
    except Exception:
        for nombre in ORIGINALES:
            (carpeta / nombre).unlink(missing_ok=True)
        raise


def validar_imagen(archivo):
    """Valida los bytes sin modificar el archivo ni sus proporciones."""
    archivo.seek(0, os.SEEK_END)
    peso = archivo.tell()
    archivo.seek(0)
    if not 0 < peso <= MAX_BYTES:
        raise ValueError("Cada imagen debe pesar como máximo 10 MB y no estar vacía.")
    try:
        with Image.open(archivo) as imagen:
            extension = FORMATOS.get(imagen.format)
            if not extension or imagen.width * imagen.height > MAX_PIXELES:
                raise ValueError("Formato o resolución de imagen no permitidos.")
            imagen.verify()
        archivo.seek(0)
        with Image.open(archivo) as imagen:
            imagen.load()
    except Exception as error:
        raise ValueError("Selecciona imágenes válidas JPG, PNG, GIF o WEBP de hasta 40 megapíxeles.") from error
    finally:
        archivo.seek(0)
    return extension


def leer_carrusel(carpeta, max_imagenes, verificar_bytes=False):
    carpeta = Path(carpeta)
    try:
        nombres = json.loads((carpeta / MANIFIESTO).read_text(encoding="utf-8"))
        if not isinstance(nombres, list) or not 1 <= len(nombres) <= max_imagenes:
            raise ValueError("Cantidad de imágenes no válida.")
        if any(not isinstance(n, str) or not NOMBRE.fullmatch(n) for n in nombres):
            raise ValueError("Nombre de imagen no válido.")
        if len(set(nombres)) != len(nombres):
            raise ValueError("El carrusel contiene imágenes duplicadas.")
        if verificar_bytes and {ruta.name for ruta in carpeta.iterdir()} != {MANIFIESTO, *nombres}:
            raise ValueError("El respaldo contiene archivos adicionales en el carrusel.")
        for nombre in nombres:
            ruta = carpeta / nombre
            if not ruta.is_file() or ruta.is_symlink():
                raise ValueError("Falta una imagen del carrusel.")
            if verificar_bytes:
                with ruta.open("rb") as archivo:
                    extension = validar_imagen(archivo)
                if ruta.suffix.lower() != "." + extension:
                    raise ValueError("La extensión no coincide con la imagen.")
    except (OSError, ValueError) as error:
        raise ValueError("El respaldo o almacenamiento del carrusel no es válido.") from error
    return nombres


def version_carrusel(nombres):
    return hashlib.sha256(json.dumps(nombres).encode("utf-8")).hexdigest()


def actualizar_carrusel(carpeta, actuales, conservar, nuevas, max_imagenes):
    carpeta = Path(carpeta)
    conservar = set(conservar)
    if not conservar.issubset(actuales):
        raise ValueError("La selección no es válida. Recarga la página.")
    if not 1 <= len(conservar) + len(nuevas) <= max_imagenes:
        raise ValueError(f"Debes conservar entre 1 y {max_imagenes} imágenes.")

    resultado = [nombre for nombre in actuales if nombre in conservar]
    creadas = []
    try:
        for foto in nuevas:
            extension = validar_imagen(foto.stream)
            nombre = f"{uuid4().hex}.{extension}"
            creadas.append(nombre)
            foto.save(str(carpeta / nombre))
            resultado.append(nombre)
        escribir_manifiesto(carpeta, resultado)
    except Exception:
        for nombre in creadas:
            (carpeta / nombre).unlink(missing_ok=True)
        raise

    # El manifiesto ya está confirmado; un fallo de limpieza no borra la selección.
    for nombre in set(actuales) - set(resultado):
        try:
            (carpeta / nombre).unlink(missing_ok=True)
        except OSError:
            pass
    return resultado
