from __future__ import annotations

from collections import defaultdict
from io import BytesIO

from PIL import Image, ImageOps, UnidentifiedImageError


class FaceServiceUnavailable(RuntimeError):
    pass


def _face_dependencies():
    try:
        import face_recognition
        import numpy as np
    except (ImportError, OSError) as exc:
        raise FaceServiceUnavailable(
            "ميزة البحث بالوجه غير متاحة؛ ثبّت متطلبات face-recognition وdlib"
        ) from exc
    return face_recognition, np


def extract_face_embeddings(image_bytes: bytes) -> list[bytes]:
    face_recognition, np = _face_dependencies()
    try:
        with Image.open(BytesIO(image_bytes)) as image:
            rgb_image = np.asarray(ImageOps.exif_transpose(image).convert("RGB"))
        encodings = face_recognition.face_encodings(rgb_image)
    except (
        UnidentifiedImageError,
        ValueError,
        OSError,
        Image.DecompressionBombError,
    ) as exc:
        raise ValueError("تعذر قراءة صورة البحث عن الوجوه") from exc
    return [encoding.astype(np.float64).tobytes() for encoding in encodings]


def find_matching_photos(
    selfie_bytes: bytes, stored_faces: list[tuple[str, bytes]], threshold: float = 0.52
) -> list[str]:
    _, np = _face_dependencies()
    selfie_embeddings = extract_face_embeddings(selfie_bytes)
    if not selfie_embeddings:
        return []

    best_distance: dict[str, float] = defaultdict(lambda: float("inf"))
    selfie_vectors = [np.frombuffer(item, dtype=np.float64) for item in selfie_embeddings]
    for photo_id, raw_embedding in stored_faces:
        candidate = np.frombuffer(raw_embedding, dtype=np.float64)
        if candidate.shape != (128,):
            continue
        distance = min(
            float(np.linalg.norm(candidate - selfie_vector))
            for selfie_vector in selfie_vectors
            if selfie_vector.shape == candidate.shape
        )
        best_distance[photo_id] = min(best_distance[photo_id], distance)
    return [photo_id for photo_id, distance in best_distance.items() if distance <= threshold]
