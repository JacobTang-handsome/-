from botocore.config import Config
from django.conf import settings
from storages.backends.s3boto3 import S3Boto3Storage


class COSPublicMediaStorage(S3Boto3Storage):
    default_acl = "public-read"
    file_overwrite = False
    querystring_auth = False
    location = "media"

    def __init__(self, *args, **kwargs):
        self.bucket_name = settings.COS_PUBLIC_BUCKET
        self.region_name = settings.COS_PUBLIC_REGION
        self.endpoint_url = settings.COS_PUBLIC_ENDPOINT_URL
        self.access_key = settings.COS_SECRET_ID
        self.secret_key = settings.COS_SECRET_KEY
        self.client_config = Config(
            s3={"addressing_style": settings.COS_S3_ADDRESSING_STYLE},
            signature_version="s3v4",
        )
        super().__init__(*args, **kwargs)

    @property
    def custom_domain(self):
        base_url = (settings.COS_PUBLIC_BASE_URL or "").strip()
        if not base_url:
            return None
        return base_url.replace("https://", "").replace("http://", "").rstrip("/")
