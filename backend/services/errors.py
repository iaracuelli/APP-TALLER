"""Errores de negocio con su código y mensaje en español."""

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class Error:
    """Error que las rutas convierten en `{"error": {"code", "message"}}`."""

    code: str
    message: str
    status: int = 400

    def to_dict(self) -> dict[str, Any]:
        return {"error": {"code": self.code, "message": self.message}}


UNAUTHORIZED = Error("UNAUTHORIZED", "No autorizado", 401)
INVALID_PASSWORD = Error("INVALID_PASSWORD", "Contraseña incorrecta", 401)
LOGIN_WAIT = Error("LOGIN_WAIT", "Esperá unos segundos.", 429)
FORBIDDEN_ORIGIN = Error("FORBIDDEN_ORIGIN", "Origen no permitido", 403)
NAME_REQUIRED = Error("NAME_REQUIRED", "el nombre es obligatorio")
NAME_TOO_LONG = Error("NAME_TOO_LONG", "el nombre supera el máximo de 80 caracteres")
DUPLICATE_NAME = Error("DUPLICATE_NAME", "ya existe un nombre con ese nombre", 409)
BRAND_DUPLICATE = Error("DUPLICATE_NAME", "ya existe una marca con ese nombre", 409)
INVALID_BRAND_TYPE = Error(
    "INVALID_BRAND_TYPE", "el tipo de marca debe ser 'propia' o 'terceros'"
)
BRAND_NOT_FOUND = Error("BRAND_NOT_FOUND", "no existe la marca", 404)
FOLDER_DUPLICATE = Error(
    "DUPLICATE_NAME", "ya existe una carpeta con ese nombre", 409
)
FOLDER_DESTINATION_OCCUPIED = Error(
    "DUPLICATE_NAME",
    "el destino ya tiene una carpeta con ese nombre",
    409,
)
FOLDER_NOT_FOUND = Error("FOLDER_NOT_FOUND", "no existe la carpeta", 404)
FOLDER_BRAND_REQUIRED = Error(
    "FOLDER_BRAND_REQUIRED", "falta la marca o la carpeta de destino"
)
FOLDER_CYCLE = Error(
    "FOLDER_CYCLE",
    "no se puede mover una carpeta dentro de sí misma o de una subcarpeta",
)
FOLDER_OTHER_BRAND = Error(
    "FOLDER_OTHER_BRAND",
    "la carpeta de destino debe ser de la misma marca",
)
CONFIRMATION_REQUIRED = Error(
    "CONFIRMATION_REQUIRED", "falta confirmar la eliminación", 409
)
GARMENT_NOT_FOUND = Error("GARMENT_NOT_FOUND", "no existe la prenda", 404)
GARMENT_FOLDER_REQUIRED = Error(
    "GARMENT_FOLDER_REQUIRED", "falta la carpeta de la prenda"
)
VARIANT_NOT_FOUND = Error("VARIANT_NOT_FOUND", "no existe la variante", 404)
VARIANT_DUPLICATE = Error(
    "DUPLICATE_NAME",
    "esa prenda ya tiene una variante con ese nombre",
    409,
)
VARIANT_ON_SET = Error(
    "VARIANT_ON_SET", "un conjunto no admite variantes"
)
INVALID_GARMENT_KIND = Error(
    "INVALID_GARMENT_KIND", "el tipo de prenda debe ser 'prenda' o 'conjunto'"
)
INVALID_SIZE = Error(
    "INVALID_SIZE", "los talles deben ser números enteros positivos"
)
SIZES_ON_UNIQUE = Error(
    "SIZES_ON_UNIQUE", "un talle único no admite talles numéricos"
)
SET_SIZE_MODE = Error(
    "SET_SIZE_MODE", "un conjunto no admite modo de talles"
)
SIZE_MODE_INVALID = Error(
    "SIZE_MODE_INVALID", "el modo de talles debe ser 'numeric' o 'unique'"
)
SET_NOT_FOUND = Error("SET_NOT_FOUND", "no existe el conjunto", 404)
SET_PIECE_REQUIRED = Error(
    "SET_PIECE_REQUIRED",
    "Un conjunto de una marca propia necesita al menos una pieza propia.",
)
SET_PIECE_OTHER_TYPE = Error(
    "SET_PIECE_OTHER_TYPE",
    "Un conjunto solo admite piezas de marcas del mismo tipo que su marca.",
)
SET_MOVE_PIECES = Error(
    "SET_MOVE_PIECES",
    "No se puede mover un conjunto con piezas a una marca de otro tipo.",
)
GARMENT_MOVE_PIECE = Error(
    "GARMENT_MOVE_PIECE",
    "No se puede mover una prenda que es pieza de un conjunto "
    "a una marca de otro tipo.",
)
SET_PIECE_IS_SET = Error(
    "SET_PIECE_IS_SET", "un conjunto no puede contener otro conjunto"
)
SET_PIECE_ARCHIVED = Error(
    "SET_PIECE_ARCHIVED",
    "la prenda está archivada; primero hay que desarchivarla",
)
SET_PIECE_DUPLICATE = Error(
    "SET_PIECE_DUPLICATE", "esa prenda ya es pieza del conjunto", 409
)
SET_PIECE_NOT_FOUND = Error(
    "SET_PIECE_NOT_FOUND", "esa prenda no es pieza del conjunto", 404
)
SET_TALLES = Error("SET_TALLES", "un conjunto no admite talles")
SET_VARIANTS = Error("SET_VARIANTS", "un conjunto no admite variantes")
SET_FABRIC = Error("SET_FABRIC", "un conjunto no admite tela")
PHOTO_LIMIT = Error("PHOTO_LIMIT", "el máximo es cinco", 409)
PHOTO_REQUIRED = Error("PHOTO_REQUIRED", "falta la foto para subir")
INVALID_IMAGE = Error("INVALID_IMAGE", "el archivo no es una imagen")
PHOTO_NOT_FOUND = Error("PHOTO_NOT_FOUND", "no existe la foto", 404)
PHOTO_FILE_DELETE_FAILED = Error(
    "PHOTO_FILE_DELETE_FAILED", "no se pudo borrar el archivo de la foto", 500
)
STOCK_NEGATIVE = Error("STOCK_NEGATIVE", "el stock no puede ser negativo")
STOCK_DECIMAL = Error("STOCK_DECIMAL", "el stock debe ser un número entero")
STOCK_NOT_A_NUMBER = Error("STOCK_NOT_A_NUMBER", "debe escribir un número entero")
STOCK_EMPTY = Error("STOCK_EMPTY", "debe escribir un número entero")
STOCK_ON_SET = Error("STOCK_ON_SET", "un conjunto no admite stock")
STOCK_ON_THIRD_PARTY = Error(
    "STOCK_ON_THIRD_PARTY", "las marcas de terceros no llevan stock"
)
STOCK_UNKNOWN_SIZE = Error(
    "STOCK_UNKNOWN_SIZE", "el talle no está en la ficha de la prenda"
)
STOCK_UNKNOWN_VARIANT = Error(
    "STOCK_UNKNOWN_VARIANT", "la variante no pertenece a la prenda"
)
STOCK_NO_UNVARIANT_ROW = Error(
    "STOCK_NO_UNVARIANT_ROW", "la fila «Sin variante» no existe"
)
STOCK_TO_THIRD_PARTY = Error(
    "STOCK_TO_THIRD_PARTY",
    "primero debe dejar el stock en 0 y quitar las variantes para mover a una marca de terceros",
)
THIRD_PARTY_VARIANTS = Error(
    "THIRD_PARTY_VARIANTS",
    "no se puede mover a una marca propia porque tiene variantes guardadas que no se pueden quitar desde la app",
)
THIRD_PARTY_STOCK = Error(
    "THIRD_PARTY_STOCK",
    "no se puede mover a una marca propia porque tiene stock guardado que no se puede quitar desde la app",
)
VARIANT_ON_THIRD_PARTY = Error(
    "VARIANT_ON_THIRD_PARTY",
    "las prendas de marcas de terceros no llevan variantes",
)
SEARCH_INVALID_FILTER = Error(
    "SEARCH_INVALID_FILTER",
    "los filtros de marca, carpeta y talle deben ser números enteros",
)
SEARCH_INVALID_BRAND_TYPE = Error(
    "SEARCH_INVALID_BRAND_TYPE",
    "el tipo de marca debe ser 'propia' o 'terceros'",
)
SEARCH_INVALID_STATE = Error(
    "SEARCH_INVALID_STATE",
    "el estado debe ser 'sin_stock', 'poco_stock' o 'con_stock'",
)
SUPPLY_NAME_REQUIRED = Error(
    "SUPPLY_NAME_REQUIRED", "el nombre es obligatorio"
)
SUPPLY_QUANTITY_REQUIRED = Error(
    "SUPPLY_QUANTITY_REQUIRED", "la cantidad es obligatoria"
)
SUPPLY_NAME_TOO_LONG = Error(
    "SUPPLY_NAME_TOO_LONG", "el máximo es 80 caracteres"
)
SUPPLY_QUANTITY_TOO_LONG = Error(
    "SUPPLY_QUANTITY_TOO_LONG", "el máximo es 40 caracteres"
)
SUPPLY_INVALID_BOUGHT = Error(
    "SUPPLY_INVALID_BOUGHT",
    "el valor de comprado debe ser verdadero o falso",
)
SUPPLY_NOT_FOUND = Error("SUPPLY_NOT_FOUND", "no existe el insumo", 404)
NOTE_TITLE_REQUIRED = Error(
    "NOTE_TITLE_REQUIRED", "el título es obligatorio"
)
NOTE_TITLE_TOO_LONG = Error(
    "NOTE_TITLE_TOO_LONG", "el máximo es 80 caracteres"
)
NOTE_TEXT_TOO_LONG = Error(
    "NOTE_TEXT_TOO_LONG", "el máximo es 2000 caracteres"
)
NOTE_NOT_FOUND = Error("NOTE_NOT_FOUND", "no existe la nota", 404)
NOTE_PHOTO_NOT_FOUND = Error(
    "NOTE_PHOTO_NOT_FOUND", "no existe la foto de la nota", 404
)
