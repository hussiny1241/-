from functools import lru_cache
from urllib.parse import quote

import boto3
from botocore.config import Config
from botocore.exceptions import BotoCoreError, ClientError

from app.config import settings


@lru_cache(maxsize=1)
def get_r2_client():
    if not settings.storage_is_configured:
        raise RuntimeError("Cloudflare R2 settings are incomplete")
    return boto3.client(
        "s3",
        endpoint_url=f"https://{settings.r2_account_id}.r2.cloudflarestorage.com",
        aws_access_key_id=settings.r2_access_key_id,
        aws_secret_access_key=settings.r2_secret_access_key,
        region_name="auto",
        config=Config(signature_version="s3v4"),
    )


def upload_bytes_to_r2(key: str, data: bytes, content_type: str) -> None:
    get_r2_client().put_object(
        Bucket=settings.r2_bucket_name,
        Key=key,
        Body=data,
        ContentType=content_type,
    )


def generate_presigned_url(
    key: str, download_filename: str | None = None, expires_in: int | None = None
) -> str:
    if settings.r2_public_base_url and not download_filename:
        return f"{settings.r2_public_base_url.rstrip('/')}/{quote(key, safe='/')}"

    params: dict[str, str] = {"Bucket": settings.r2_bucket_name, "Key": key}
    if download_filename:
        params["ResponseContentDisposition"] = (
            f"attachment; filename*=UTF-8''{quote(download_filename, safe='')}"
        )
    return get_r2_client().generate_presigned_url(
        "get_object",
        Params=params,
        ExpiresIn=expires_in or settings.r2_presign_expires,
    )


def delete_object_from_r2(key: str) -> None:
    get_r2_client().delete_object(Bucket=settings.r2_bucket_name, Key=key)


__all__ = ["BotoCoreError", "ClientError", "delete_object_from_r2", "generate_presigned_url", "upload_bytes_to_r2"]
