import posixpath
import uuid
from pathlib import PurePosixPath

import boto3
from django.conf import settings
from rest_framework import permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import FileAsset
from .serializers import FileAssetSerializer, FileConfirmSerializer, UploadCredentialSerializer


ALLOWED_UPLOADS = {
    FileAsset.FileType.AVATAR: {
        "bucket_kind": "public",
        "prefix": "avatars",
        "mime_types": {"image/jpeg", "image/png", "image/webp"},
        "extensions": {"jpg", "jpeg", "png", "webp"},
        "max_size": 2 * 1024 * 1024,
    },
    FileAsset.FileType.CREDENTIAL: {
        "bucket_kind": "private",
        "prefix": "credentials",
        "mime_types": {"image/jpeg", "image/png", "image/webp", "application/pdf"},
        "extensions": {"jpg", "jpeg", "png", "webp", "pdf"},
        "max_size": 10 * 1024 * 1024,
    },
    FileAsset.FileType.POST: {
        "bucket_kind": "public",
        "prefix": "posts",
        "mime_types": {"image/jpeg", "image/png", "image/webp"},
        "extensions": {"jpg", "jpeg", "png", "webp"},
        "max_size": 8 * 1024 * 1024,
    },
    FileAsset.FileType.REPORT: {
        "bucket_kind": "private",
        "prefix": "reports",
        "mime_types": {"image/jpeg", "image/png", "image/webp", "application/pdf"},
        "extensions": {"jpg", "jpeg", "png", "webp", "pdf"},
        "max_size": 10 * 1024 * 1024,
    },
}


def _extension(file_name):
    suffix = PurePosixPath(str(file_name or "")).suffix.lower().lstrip(".")
    return suffix or "bin"


def _bucket_config(file_type):
    bucket_kind = ALLOWED_UPLOADS[file_type]["bucket_kind"]
    if bucket_kind == "public":
        return {
            "bucket": settings.COS_PUBLIC_BUCKET,
            "region": settings.COS_PUBLIC_REGION,
            "base_url": settings.COS_PUBLIC_BASE_URL,
            "endpoint_url": settings.COS_PUBLIC_ENDPOINT_URL,
        }
    return {
        "bucket": settings.COS_PRIVATE_BUCKET,
        "region": settings.COS_PRIVATE_REGION,
        "base_url": settings.COS_PRIVATE_BASE_URL,
        "endpoint_url": settings.COS_PRIVATE_ENDPOINT_URL,
    }


def _file_url(file_key, bucket_config):
    if bucket_config["base_url"]:
        return f"{bucket_config['base_url'].rstrip('/')}/{file_key}"
    if not bucket_config["bucket"] or not bucket_config["region"]:
        return ""
    return f"https://{bucket_config['bucket']}.cos.{bucket_config['region']}.myqcloud.com/{file_key}"


def _cos_client(bucket_config):
    return boto3.client(
        "s3",
        endpoint_url=bucket_config["endpoint_url"] or None,
        region_name=bucket_config["region"] or None,
        aws_access_key_id=settings.COS_SECRET_ID,
        aws_secret_access_key=settings.COS_SECRET_KEY,
    )


def _validate_upload_payload(file_type, file_name, mime_type, size):
    policy = ALLOWED_UPLOADS[file_type]
    extension = _extension(file_name)
    if mime_type not in policy["mime_types"]:
        return f"Unsupported file MIME type: {mime_type}"
    if extension not in policy["extensions"]:
        return f"Unsupported file extension: {extension}"
    if size > min(policy["max_size"], settings.COS_UPLOAD_MAX_SIZE):
        return "File is too large."
    return ""


class UploadCredentialView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        serializer = UploadCredentialSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        payload = serializer.validated_data
        file_type = payload["file_type"]
        mime_type = payload["mime_type"].lower()
        file_name = payload["file_name"]
        size = payload["size"]

        error = _validate_upload_payload(file_type, file_name, mime_type, size)
        if error:
            return Response({"detail": error}, status=status.HTTP_400_BAD_REQUEST)
        bucket_config = _bucket_config(file_type)
        if not (
            settings.COS_SECRET_ID
            and settings.COS_SECRET_KEY
            and bucket_config["bucket"]
            and bucket_config["region"]
        ):
            return Response({"detail": "COS upload is not configured."}, status=status.HTTP_503_SERVICE_UNAVAILABLE)

        prefix = ALLOWED_UPLOADS[file_type]["prefix"]
        upload_prefix = settings.COS_UPLOAD_PREFIX.strip("/")
        file_key = posixpath.join(
            upload_prefix,
            prefix,
            f"user_{request.user.id}",
            f"{uuid.uuid4().hex}.{_extension(file_name)}",
        ).lstrip("/")
        file_url = _file_url(file_key, bucket_config)

        conditions = [
            {"Content-Type": mime_type},
            ["content-length-range", 1, min(ALLOWED_UPLOADS[file_type]["max_size"], settings.COS_UPLOAD_MAX_SIZE)],
        ]
        fields = {"Content-Type": mime_type}
        presigned = _cos_client(bucket_config).generate_presigned_post(
            Bucket=bucket_config["bucket"],
            Key=file_key,
            Fields=fields,
            Conditions=conditions,
            ExpiresIn=settings.COS_UPLOAD_PRESIGN_EXPIRES,
        )

        return Response(
            {
                "file_key": file_key,
                "file_url": file_url,
                "upload_url": presigned["url"],
                "method": "POST",
                "form_data": presigned["fields"],
                "headers": {},
                "expires_in": settings.COS_UPLOAD_PRESIGN_EXPIRES,
                "max_size": min(ALLOWED_UPLOADS[file_type]["max_size"], settings.COS_UPLOAD_MAX_SIZE),
            }
        )


class FileConfirmView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        serializer = FileConfirmSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        payload = serializer.validated_data
        file_key = payload["file_key"].lstrip("/")
        file_type = payload["file_type"]
        policy_prefix = ALLOWED_UPLOADS[file_type]["prefix"]
        upload_prefix = settings.COS_UPLOAD_PREFIX.strip("/")
        expected_prefix = posixpath.join(upload_prefix, policy_prefix, f"user_{request.user.id}").lstrip("/")
        if not file_key.startswith(f"{expected_prefix}/"):
            return Response({"detail": "Invalid file key owner or type."}, status=status.HTTP_400_BAD_REQUEST)

        file_asset, _ = FileAsset.objects.update_or_create(
            file_key=file_key,
            defaults={
                "owner_user": request.user,
                "file_url": payload["file_url"],
                "file_type": file_type,
                "mime_type": payload.get("mime_type", ""),
                "size": payload.get("size", 0),
            },
        )
        return Response(FileAssetSerializer(file_asset).data, status=status.HTTP_201_CREATED)
