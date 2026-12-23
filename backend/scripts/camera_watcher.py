import json
import mimetypes
import os
import time
from pathlib import Path

import requests

WATCH_DIR = Path(os.getenv("CAMERA_WATCH_DIR", "./camera-inbox"))
ALBUM_CODE = os.getenv("ALBUM_CODE", "")
API_BASE_URL = os.getenv("API_BASE_URL", "http://localhost:8000").rstrip("/")
ADMIN_TOKEN = os.getenv("ADMIN_TOKEN", "")
LOG_FILE = Path(os.getenv("UPLOADED_LOG_FILE", "uploaded_log.json"))
ALLOWED_EXTS = {".jpg", ".jpeg", ".png", ".webp"}
MAX_RETRIES = int(os.getenv("UPLOAD_MAX_RETRIES", "5"))


def load_uploaded() -> set[str]:
    if not LOG_FILE.exists():
        return set()
    try:
        value = json.loads(LOG_FILE.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise RuntimeError(f"تعذر قراءة سجل الملفات المرفوعة: {LOG_FILE}") from exc
    if not isinstance(value, list) or not all(isinstance(item, str) for item in value):
        raise RuntimeError(f"صيغة سجل الرفع غير صالحة: {LOG_FILE}")
    return set(value)


def save_uploaded(uploaded: set[str]) -> None:
    LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
    temporary = LOG_FILE.with_suffix(LOG_FILE.suffix + ".tmp")
    try:
        temporary.write_text(
            json.dumps(sorted(uploaded), ensure_ascii=False, indent=2), encoding="utf-8"
        )
        temporary.replace(LOG_FILE)
    except OSError as exc:
        raise RuntimeError(f"تعذر حفظ سجل الملفات المرفوعة: {LOG_FILE}") from exc


def file_key(path: Path) -> str:
    stat = path.stat()
    return f"{path.resolve()}:{stat.st_size}:{stat.st_mtime_ns}"


def wait_until_file_stable(path: Path, checks: int = 3, delay: float = 0.8) -> bool:
    last_size = -1
    stable_checks = 0
    for _ in range(25):
        try:
            size = path.stat().st_size
        except FileNotFoundError:
            return False
        if size > 0 and size == last_size:
            stable_checks += 1
            if stable_checks >= checks:
                return True
        else:
            stable_checks = 0
            last_size = size
        time.sleep(delay)
    return False


def upload_with_retry(path: Path) -> tuple[bool, bool]:
    endpoint = f"{API_BASE_URL}/api/albums/{requests.utils.quote(ALBUM_CODE, safe='')}/upload"
    headers = {"X-Admin-Token": ADMIN_TOKEN}
    content_type = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
    for attempt in range(1, MAX_RETRIES + 1):
        try:
            with path.open("rb") as image_file:
                response = requests.post(
                    endpoint,
                    headers=headers,
                    files={"file": (path.name, image_file, content_type)},
                    timeout=(10, 120),
                )
            if response.status_code in (200, 201):
                return True, False
            print(f"[{attempt}/{MAX_RETRIES}] {path.name}: HTTP {response.status_code}")
            if response.status_code < 500 and response.status_code not in (408, 429):
                return False, True
        except requests.RequestException as exc:
            print(f"[{attempt}/{MAX_RETRIES}] خطأ شبكة مع {path.name}: {exc}")
        if attempt < MAX_RETRIES:
            time.sleep(min(2**attempt, 30))
    return False, False


def main() -> None:
    if not ALBUM_CODE:
        raise SystemExit("يجب ضبط ALBUM_CODE في متغيرات البيئة.")
    if not ADMIN_TOKEN:
        raise SystemExit("يجب ضبط ADMIN_TOKEN في متغيرات البيئة.")
    WATCH_DIR.mkdir(parents=True, exist_ok=True)
    uploaded = load_uploaded()
    rejected: set[str] = set()
    print(f"مراقبة {WATCH_DIR} للألبوم {ALBUM_CODE}")

    while True:
        try:
            candidates = sorted(WATCH_DIR.iterdir(), key=lambda item: item.name.lower())
        except OSError as exc:
            print(f"تعذر قراءة مجلد المراقبة: {exc}")
            time.sleep(3)
            continue
        for path in candidates:
            try:
                if not path.is_file() or path.suffix.lower() not in ALLOWED_EXTS:
                    continue
                key = file_key(path)
                if key in uploaded or key in rejected or not wait_until_file_stable(path):
                    continue
                key = file_key(path)
                if key in uploaded or key in rejected:
                    continue
                success, permanent_failure = upload_with_retry(path)
                if success:
                    uploaded.add(key)
                    save_uploaded(uploaded)
                    print(f"تم الرفع: {path.name}")
                elif permanent_failure:
                    rejected.add(key)
                    print(f"رفض الخادم {path.name} نهائياً؛ صحح الرمز أو الملف ثم غيّره لإعادة المحاولة.")
                else:
                    print(f"لم ينجح رفع {path.name}، ستتم المحاولة في دورة لاحقة.")
            except OSError as exc:
                print(f"تعذر معالجة {path.name}: {exc}")
        time.sleep(2)


if __name__ == "__main__":
    main()
