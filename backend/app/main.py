import hmac
import logging
import uuid
from io import BytesIO

from fastapi import Depends, FastAPI, File, Header, HTTPException, UploadFile, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response
from PIL import Image, ImageOps, UnidentifiedImageError
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from app.config import settings
from app.database import Base, engine, get_db
from app.models import Album, FaceEmbedding, Photo
from app.services.face_service import (
    FaceServiceUnavailable,
    extract_face_embeddings,
    find_matching_photos,
)
from app.services.qr_service import generate_album_qr_bytes
from app.services.storage import (
    BotoCoreError,
    ClientError,
    delete_object_from_r2,
    generate_presigned_url,
    upload_bytes_to_r2,
)

logger = logging.getLogger(__name__)
Image.MAX_IMAGE_PIXELS = 40_000_000
app = FastAPI(title=settings.app_name, version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins or ["http://localhost:3000"],
    allow_methods=["GET", "POST", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type", "X-Admin-Token"],
)


class AlbumInput(BaseModel):
    code: str = Field(min_length=3, max_length=64, pattern=r"^[a-zA-Z0-9][a-zA-Z0-9_-]*$")
    title: str = Field(min_length=1, max_length=200)

    @field_validator("title")
    @classmethod
    def normalize_title(cls, value: str) -> str:
        title = value.strip()
        if not title:
            raise ValueError("اسم الألبوم مطلوب")
        return title


@app.on_event("startup")
def create_tables() -> None:
    Base.metadata.create_all(bind=engine)


def verify_admin(x_admin_token: str | None = Header(default=None)) -> None:
    if not settings.admin_token:
        raise HTTPException(status_code=503, detail="ADMIN_TOKEN غير مضبوط على الخادم")
    if not x_admin_token or not hmac.compare_digest(
        x_admin_token.encode("utf-8"), settings.admin_token.encode("utf-8")
    ):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="غير مصرح بالدخول")


def require_storage() -> None:
    if not settings.storage_is_configured:
        raise HTTPException(status_code=503, detail="إعدادات Cloudflare R2 غير مكتملة")


def get_album_or_404(db: Session, album_code: str) -> Album:
    album = db.query(Album).filter(Album.code == album_code).first()
    if album is None:
        raise HTTPException(status_code=404, detail="الألبوم غير موجود")
    return album


def next_photo_number(db: Session, album_id: str) -> str:
    numbers = db.query(Photo.photo_number).filter(Photo.album_id == album_id).all()
    highest = 0
    for (value,) in numbers:
        prefix, separator, suffix = value.rpartition("-")
        if prefix == "IMG" and separator and suffix.isascii() and suffix.isdigit():
            highest = max(highest, int(suffix))
    return f"IMG-{highest + 1:04d}"


def serialize_photo(photo: Photo, album_code: str) -> dict[str, str]:
    try:
        return {
            "id": photo.id,
            "photo_number": photo.photo_number,
            "original_name": photo.original_name,
            "thumb": generate_presigned_url(photo.thumb_key),
            "orig": generate_presigned_url(photo.orig_key, download_filename=photo.original_name),
            "album_code": album_code,
        }
    except (BotoCoreError, ClientError, RuntimeError) as exc:
        logger.exception("Could not create photo URLs")
        raise HTTPException(status_code=502, detail="تعذر إنشاء روابط الصور من التخزين") from exc


def read_valid_image(upload: UploadFile) -> tuple[bytes, str, str, Image.Image]:
    content = upload.file.read(settings.max_upload_bytes + 1)
    if not content:
        raise HTTPException(status_code=400, detail="الملف فارغ")
    if len(content) > settings.max_upload_bytes:
        raise HTTPException(status_code=413, detail="حجم الصورة يتجاوز الحد المسموح")
    try:
        with Image.open(BytesIO(content)) as image:
            image.verify()
        with Image.open(BytesIO(content)) as image:
            image_format = (image.format or "").upper()
            if image_format not in {"JPEG", "PNG", "WEBP"}:
                raise HTTPException(status_code=415, detail="الصيغ المدعومة: JPG وPNG وWEBP")
            thumbnail = ImageOps.exif_transpose(image).convert("RGB")
    except (
        UnidentifiedImageError,
        OSError,
        Image.DecompressionBombError,
    ) as exc:
        raise HTTPException(status_code=400, detail="الملف المرفوع ليس صورة صالحة") from exc

    extensions = {"JPEG": ".jpg", "PNG": ".png", "WEBP": ".webp"}
    content_types = {"JPEG": "image/jpeg", "PNG": "image/png", "WEBP": "image/webp"}
    return content, extensions[image_format], content_types[image_format], thumbnail


def remove_uploaded_objects(keys: list[str]) -> None:
    for key in keys:
        try:
            delete_object_from_r2(key)
        except (BotoCoreError, ClientError, RuntimeError):
            logger.exception("Failed to clean up R2 object %s", key)


@app.get("/healthz")
def healthcheck(db: Session = Depends(get_db)) -> dict[str, str]:
    try:
        db.execute(text("SELECT 1"))
    except SQLAlchemyError as exc:
        logger.exception("Database health check failed")
        raise HTTPException(status_code=503, detail="قاعدة البيانات غير متاحة") from exc
    return {"status": "ok"}


@app.get("/api/admin/session", dependencies=[Depends(verify_admin)])
def check_admin_session() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/api/albums", status_code=201, dependencies=[Depends(verify_admin)])
def create_album(payload: AlbumInput, db: Session = Depends(get_db)) -> dict[str, str]:
    if db.query(Album).filter(Album.code == payload.code).first():
        raise HTTPException(status_code=409, detail="رمز الألبوم مستخدم مسبقاً")
    album = Album(code=payload.code, title=payload.title.strip())
    db.add(album)
    try:
        db.commit()
        db.refresh(album)
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="رمز الألبوم مستخدم مسبقاً") from exc
    except SQLAlchemyError as exc:
        db.rollback()
        logger.exception("Could not create album")
        raise HTTPException(status_code=500, detail="تعذر إنشاء الألبوم") from exc
    return {"id": album.id, "code": album.code, "title": album.title}


@app.get("/api/albums/{album_code}/photos")
def get_album_photos(album_code: str, db: Session = Depends(get_db)) -> dict[str, list[dict[str, str]]]:
    album = db.query(Album).filter(Album.code == album_code).first()
    if album is None:
        return {"photos": []}
    photos = (
        db.query(Photo)
        .filter(Photo.album_id == album.id)
        .order_by(Photo.created_at.asc(), Photo.id.asc())
        .all()
    )
    return {"photos": [serialize_photo(photo, album_code) for photo in photos]}


@app.post(
    "/api/albums/{album_code}/upload",
    status_code=201,
    dependencies=[Depends(verify_admin), Depends(require_storage)],
)
def upload_photo(
    album_code: str,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    album = db.query(Album).filter(Album.code == album_code).with_for_update().first()
    if album is None:
        raise HTTPException(status_code=404, detail="أنشئ الألبوم قبل رفع الصور")
    content, extension, content_type, thumbnail = read_valid_image(file)
    photo_id = str(uuid.uuid4())
    filename = (file.filename or "image").replace("\\", "/").rsplit("/", 1)[-1][:255] or "image"
    original_key = f"albums/{album_code}/originals/{photo_id}{extension}"
    thumb_key = f"albums/{album_code}/thumbs/{photo_id}.jpg"
    uploaded_keys: list[str] = []

    try:
        uploaded_keys.append(original_key)
        upload_bytes_to_r2(original_key, content, content_type)
        thumbnail.thumbnail((1000, 1000))
        thumb_buffer = BytesIO()
        thumbnail.save(thumb_buffer, format="JPEG", quality=82, optimize=True)
        uploaded_keys.append(thumb_key)
        upload_bytes_to_r2(thumb_key, thumb_buffer.getvalue(), "image/jpeg")
    except (BotoCoreError, ClientError, RuntimeError) as exc:
        remove_uploaded_objects(uploaded_keys)
        logger.exception("R2 upload failed for album %s", album_code)
        raise HTTPException(status_code=502, detail="تعذر حفظ الصورة في التخزين") from exc

    try:
        embeddings = extract_face_embeddings(content)
    except FaceServiceUnavailable as exc:
        remove_uploaded_objects(uploaded_keys)
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except (ValueError, RuntimeError) as exc:
        remove_uploaded_objects(uploaded_keys)
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    photo_number = next_photo_number(db, album.id)
    photo = Photo(
        id=photo_id,
        album_id=album.id,
        photo_number=photo_number,
        original_name=filename,
        orig_key=original_key,
        thumb_key=thumb_key,
        content_type=content_type,
    )
    db.add(photo)
    db.add_all(
        FaceEmbedding(photo_id=photo_id, album_id=album.id, embedding=embedding)
        for embedding in embeddings
    )
    try:
        db.commit()
        db.refresh(photo)
    except SQLAlchemyError as exc:
        db.rollback()
        remove_uploaded_objects(uploaded_keys)
        logger.exception("Could not save photo metadata")
        raise HTTPException(status_code=500, detail="تعذر حفظ بيانات الصورة") from exc
    return {
        "status": "ok",
        "photo": serialize_photo(photo, album_code),
        "faces_found": len(embeddings),
    }


@app.delete(
    "/api/albums/{album_code}/photos/{photo_id}",
    dependencies=[Depends(verify_admin), Depends(require_storage)],
)
def delete_photo(album_code: str, photo_id: str, db: Session = Depends(get_db)) -> dict[str, str]:
    album = get_album_or_404(db, album_code)
    photo = db.query(Photo).filter(Photo.id == photo_id, Photo.album_id == album.id).first()
    if photo is None:
        raise HTTPException(status_code=404, detail="الصورة غير موجودة")
    try:
        delete_object_from_r2(photo.orig_key)
        delete_object_from_r2(photo.thumb_key)
    except (BotoCoreError, ClientError, RuntimeError) as exc:
        logger.exception("Could not delete photo objects")
        raise HTTPException(status_code=502, detail="تعذر حذف الصورة من التخزين") from exc
    db.delete(photo)
    try:
        db.commit()
    except SQLAlchemyError as exc:
        db.rollback()
        logger.exception("Could not delete photo metadata")
        raise HTTPException(status_code=500, detail="حذفت الملفات لكن تعذر تحديث قاعدة البيانات") from exc
    return {"status": "deleted", "id": photo_id}


@app.post("/api/albums/{album_code}/search-selfie")
def search_by_selfie(
    album_code: str, selfie: UploadFile = File(...), db: Session = Depends(get_db)
) -> dict[str, list[str]]:
    album = db.query(Album).filter(Album.code == album_code).first()
    if album is None:
        return {"matched_ids": []}
    content = selfie.file.read(settings.max_upload_bytes + 1)
    if not content:
        raise HTTPException(status_code=400, detail="الصورة فارغة")
    if len(content) > settings.max_upload_bytes:
        raise HTTPException(status_code=413, detail="حجم الصورة يتجاوز الحد المسموح")
    rows = db.query(FaceEmbedding).filter(FaceEmbedding.album_id == album.id).all()
    if not rows:
        return {"matched_ids": []}
    try:
        matched_ids = find_matching_photos(
            content, [(row.photo_id, row.embedding) for row in rows]
        )
    except FaceServiceUnavailable as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except (ValueError, RuntimeError) as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return {"matched_ids": matched_ids}


@app.get(
    "/api/albums/{album_code}/qr",
    dependencies=[Depends(verify_admin)],
    response_class=Response,
)
def get_album_qr(album_code: str, db: Session = Depends(get_db)) -> Response:
    album = get_album_or_404(db, album_code)
    album_url = f"{settings.default_base_url.rstrip('/')}/e/{album.code}"
    return Response(content=generate_album_qr_bytes(album_url), media_type="image/png")
