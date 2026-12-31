"""Tablas de la base."""

from datetime import datetime, timezone

from sqlalchemy import Index, text

from backend.db import db


class Brand(db.Model):
    """Marca: propia (lleva stock) o de terceros (solo ficha técnica)."""

    __tablename__ = "marca"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(80), nullable=False)
    name_key = db.Column(db.String(80), nullable=False, unique=True)
    type = db.Column(db.String(20), nullable=False)

    __table_args__ = (
        db.CheckConstraint(
            "type IN ('propia', 'terceros')", name="ck_marca_type"
        ),
    )


class Folder(db.Model):
    """Carpeta dentro de una marca; `parent_id` nulo es la raíz de la marca."""

    __tablename__ = "carpeta"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(80), nullable=False)
    name_key = db.Column(db.String(80), nullable=False)
    brand_id = db.Column(
        db.Integer, db.ForeignKey("marca.id"), nullable=False, index=True
    )
    parent_id = db.Column(
        db.Integer, db.ForeignKey("carpeta.id"), nullable=True, index=True
    )

    __table_args__ = (
        db.UniqueConstraint(
            "parent_id", "name_key", name="uq_carpeta_parent_name"
        ),
        # SQLite deja varios NULL en un índice único: la raíz se controla aparte.
        Index(
            "uq_carpeta_root_name",
            "brand_id",
            "name_key",
            unique=True,
            sqlite_where=text("parent_id IS NULL"),
        ),
    )


class Garment(db.Model):
    """Prenda (o conjunto) dentro de una carpeta; el nombre no es único (RF-55)."""

    __tablename__ = "prenda"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(80), nullable=False)
    name_key = db.Column(db.String(80), nullable=False)
    kind = db.Column(db.String(20), nullable=False, default="prenda")
    description = db.Column(db.Text, nullable=False, default="")
    fabric = db.Column(db.Text, nullable=False, default="")
    folder_id = db.Column(
        db.Integer, db.ForeignKey("carpeta.id"), nullable=False, index=True
    )
    archived = db.Column(db.Boolean, nullable=False, default=False)
    size_mode = db.Column(
        db.String(10),
        nullable=False,
        default="numeric",
        server_default="numeric",
    )

    __table_args__ = (
        db.CheckConstraint(
            "kind IN ('prenda', 'conjunto')", name="ck_prenda_kind"
        ),
        db.CheckConstraint(
            "size_mode IN ('numeric', 'unique')", name="ck_prenda_size_mode"
        ),
    )


class Variant(db.Model):
    """Variante de una prenda (color o estampa); nombre único por prenda (RF-28)."""

    __tablename__ = "variante"

    id = db.Column(db.Integer, primary_key=True)
    garment_id = db.Column(
        db.Integer, db.ForeignKey("prenda.id"), nullable=False, index=True
    )
    name = db.Column(db.String(80), nullable=False)
    name_key = db.Column(db.String(80), nullable=False)

    __table_args__ = (
        db.UniqueConstraint(
            "garment_id", "name_key", name="uq_variante_prenda_name"
        ),
    )


class Stock(db.Model):
    """Cantidad por prenda, variante (o «Sin variante») y talle (RF-2).

    `variante_key` vale 0 para la fila «Sin variante»; si hay variante, es su id.
    Así el índice único controla los dos casos aunque `variante_id` sea NULL.
    En una prenda de talle único, la columna «Único» se guarda con `talle = 0`
    (`stock.UNIQUE_TALLE`); los talles numéricos son positivos y nunca chocan.
    """

    __tablename__ = "stock"

    id = db.Column(db.Integer, primary_key=True)
    prenda_id = db.Column(
        db.Integer, db.ForeignKey("prenda.id"), nullable=False, index=True
    )
    variante_id = db.Column(
        db.Integer, db.ForeignKey("variante.id"), nullable=True, index=True
    )
    variante_key = db.Column(db.Integer, nullable=False, default=0)
    talle = db.Column(db.Integer, nullable=False)
    cantidad = db.Column(db.Integer, nullable=False, default=0)

    __table_args__ = (
        db.UniqueConstraint(
            "prenda_id",
            "variante_key",
            "talle",
            name="uq_stock_prenda_variante_talle",
        ),
        db.CheckConstraint("cantidad >= 0", name="ck_stock_cantidad"),
        db.CheckConstraint(
            "(variante_id IS NULL AND variante_key = 0)"
            " OR (variante_id IS NOT NULL AND variante_key = variante_id)",
            name="ck_stock_variante",
        ),
    )


class Photo(db.Model):
    """Foto de una prenda o de una variante; exactamente un dueño (RF-18)."""

    __tablename__ = "foto"

    id = db.Column(db.Integer, primary_key=True)
    garment_id = db.Column(
        db.Integer, db.ForeignKey("prenda.id"), nullable=True, index=True
    )
    variant_id = db.Column(
        db.Integer, db.ForeignKey("variante.id"), nullable=True, index=True
    )
    filename = db.Column(db.String(255), nullable=False, unique=True)
    position = db.Column(db.Integer, nullable=False, default=1)

    __table_args__ = (
        db.CheckConstraint(
            "(garment_id IS NOT NULL) <> (variant_id IS NOT NULL)",
            name="ck_foto_un_dueno",
        ),
    )


class SetPiece(db.Model):
    """Pieza de un conjunto: enlaza una prenda sin copiarla (RF-37, RF-41)."""

    __tablename__ = "pieza_conjunto"

    id = db.Column(db.Integer, primary_key=True)
    conjunto_id = db.Column(
        db.Integer, db.ForeignKey("prenda.id"), nullable=False, index=True
    )
    pieza_id = db.Column(
        db.Integer, db.ForeignKey("prenda.id"), nullable=False, index=True
    )
    position = db.Column(db.Integer, nullable=False, default=1)

    __table_args__ = (
        db.UniqueConstraint(
            "conjunto_id", "pieza_id", name="uq_pieza_conjunto_par"
        ),
    )


class Size(db.Model):
    """Talle de una prenda: entero positivo, único por prenda (RF-58)."""

    __tablename__ = "talle"

    id = db.Column(db.Integer, primary_key=True)
    garment_id = db.Column(
        db.Integer, db.ForeignKey("prenda.id"), nullable=False, index=True
    )
    value = db.Column(db.Integer, nullable=False)

    __table_args__ = (
        db.UniqueConstraint(
            "garment_id", "value", name="uq_talle_prenda_value"
        ),
    )


class Supply(db.Model):
    """Insumo de la lista única del taller (RF-1, RF-3, RF-43)."""

    __tablename__ = "supply"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(80), nullable=False)
    quantity = db.Column(db.String(40), nullable=False)
    bought = db.Column(db.Boolean, nullable=False, default=False)
    position = db.Column(db.Integer, nullable=False, default=1)

    __table_args__ = (
        db.CheckConstraint("position >= 1", name="ck_supply_position"),
    )


def _utcnow():
    return datetime.now(timezone.utc)


class Note(db.Model):
    """Nota del taller con título, texto opcional y fotos propias (RF-16)."""

    __tablename__ = "note"

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(80), nullable=False)
    text = db.Column(db.Text, nullable=False, default="")
    created_at = db.Column(
        db.DateTime(timezone=True), nullable=False, default=_utcnow
    )

    photos = db.relationship(
        "NotePhoto",
        back_populates="note",
        cascade="all, delete-orphan",
        order_by="NotePhoto.position, NotePhoto.id",
    )


class NotePhoto(db.Model):
    """Foto de una nota; no comparte cupo ni conteos con `foto` (RF-16, RF-27)."""

    __tablename__ = "note_photo"

    id = db.Column(db.Integer, primary_key=True)
    note_id = db.Column(
        db.Integer, db.ForeignKey("note.id"), nullable=False, index=True
    )
    filename = db.Column(db.String(255), nullable=False, unique=True)
    position = db.Column(db.Integer, nullable=False, default=1)

    note = db.relationship("Note", back_populates="photos")

    __table_args__ = (
        db.CheckConstraint("position >= 1", name="ck_note_photo_position"),
    )


class AuthSession(db.Model):
    """Sesión del servidor: solo guarda el hash del token (RF-13, RF-17)."""

    __tablename__ = "auth_session"

    id = db.Column(db.Integer, primary_key=True)
    token_hash = db.Column(db.String(64), nullable=False, unique=True)
    created_at = db.Column(
        db.DateTime(timezone=True), nullable=False, default=_utcnow
    )
    expires_at = db.Column(db.DateTime(timezone=True), nullable=False)


class AuthState(db.Model):
    """Estado de una fila con la huella derivada de la contraseña (RF-1, RF-16)."""

    __tablename__ = "auth_state"

    id = db.Column(db.Integer, primary_key=True)
    password_fingerprint = db.Column(db.String(128), nullable=False)

    __table_args__ = (
        db.CheckConstraint("id = 1", name="ck_auth_state_id"),
    )
