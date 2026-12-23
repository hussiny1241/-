import argparse
import logging
from datetime import datetime, timedelta, timezone

from sqlalchemy import not_

from app.config import settings
from app.database import SessionLocal
from app.models import Album, Photo
from app.services.storage import (
    BotoCoreError,
    ClientError,
    delete_object_from_r2,
)

logger = logging.getLogger(__name__)


def main() -> None:
    parser = argparse.ArgumentParser(description="Remove photo records older than the retention window.")
    parser.add_argument("--days", type=int, default=60, help="Retention period in days (default: 60).")
    parser.add_argument(
        "--execute",
        action="store_true",
        help="Delete expired objects and records. Without this option, only show a preview.",
    )
    args = parser.parse_args()
    if args.days < 1:
        parser.error("--days must be at least 1")
    if args.execute and not settings.storage_is_configured:
        parser.error("Configure Cloudflare R2 before deleting expired photos.")

    cutoff = datetime.now(timezone.utc) - timedelta(days=args.days)
    with SessionLocal() as db:
        photos = db.query(Photo).filter(Photo.created_at < cutoff).order_by(Photo.created_at).all()
        print(f"{len(photos)} photos older than {args.days} days.")
        if not args.execute:
            print("Preview only. Pass --execute to delete files and database records.")
            return

        for photo in photos:
            try:
                delete_object_from_r2(photo.orig_key)
                delete_object_from_r2(photo.thumb_key)
            except (BotoCoreError, ClientError, RuntimeError):
                db.rollback()
                logger.exception("Could not remove R2 objects for photo %s", photo.id)
                raise
            db.delete(photo)
            db.commit()

        old_empty_albums = (
            db.query(Album)
            .filter(Album.created_at < cutoff, not_(Album.photos.any()))
            .all()
        )
        for album in old_empty_albums:
            db.delete(album)
        db.commit()
        print(f"Removed {len(photos)} photos and {len(old_empty_albums)} empty albums.")


if __name__ == "__main__":
    main()
