from django.contrib.auth import get_user_model
from django.test import override_settings
from rest_framework import status
from rest_framework.test import APITestCase

from .models import FileAsset


class FileUploadRoutingTests(APITestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username="upload-user",
            password="StrongPass123!",
        )
        self.client.force_authenticate(self.user)

    @override_settings(
        COS_SECRET_ID="secret-id",
        COS_SECRET_KEY="secret-key",
        COS_PUBLIC_BUCKET="public-bucket-1250000000",
        COS_PUBLIC_REGION="ap-shanghai",
        COS_PUBLIC_BASE_URL="https://public.example.com",
        COS_PUBLIC_ENDPOINT_URL="https://cos.ap-shanghai.myqcloud.com",
        COS_PRIVATE_BUCKET="private-bucket-1250000000",
        COS_PRIVATE_REGION="ap-shanghai",
        COS_PRIVATE_BASE_URL="https://private.example.com",
        COS_PRIVATE_ENDPOINT_URL="https://cos.ap-shanghai.myqcloud.com",
    )
    def test_public_file_types_return_public_bucket_url(self):
        response = self.client.post(
            "/api/upload/credential/",
            {
                "file_type": FileAsset.FileType.AVATAR,
                "file_name": "avatar.png",
                "mime_type": "image/png",
                "size": 1024,
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(response.data["file_url"].startswith("https://public.example.com/"))

    @override_settings(
        COS_SECRET_ID="secret-id",
        COS_SECRET_KEY="secret-key",
        COS_PUBLIC_BUCKET="public-bucket-1250000000",
        COS_PUBLIC_REGION="ap-shanghai",
        COS_PUBLIC_BASE_URL="",
        COS_PUBLIC_ENDPOINT_URL="https://cos.ap-shanghai.myqcloud.com",
        COS_PRIVATE_BUCKET="private-bucket-1250000000",
        COS_PRIVATE_REGION="ap-shanghai",
        COS_PRIVATE_BASE_URL="https://private.example.com",
        COS_PRIVATE_ENDPOINT_URL="https://cos.ap-shanghai.myqcloud.com",
    )
    def test_public_file_types_fallback_to_cos_https_url(self):
        response = self.client.post(
            "/api/upload/credential/",
            {
                "file_type": FileAsset.FileType.POST,
                "file_name": "post.png",
                "mime_type": "image/png",
                "size": 1024,
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(
            response.data["file_url"].startswith(
                "https://public-bucket-1250000000.cos.ap-shanghai.myqcloud.com/"
            )
        )

    @override_settings(
        COS_SECRET_ID="secret-id",
        COS_SECRET_KEY="secret-key",
        COS_PUBLIC_BUCKET="public-bucket-1250000000",
        COS_PUBLIC_REGION="ap-shanghai",
        COS_PUBLIC_BASE_URL="https://public.example.com",
        COS_PUBLIC_ENDPOINT_URL="https://cos.ap-shanghai.myqcloud.com",
        COS_PRIVATE_BUCKET="private-bucket-1250000000",
        COS_PRIVATE_REGION="ap-shanghai",
        COS_PRIVATE_BASE_URL="https://private.example.com",
        COS_PRIVATE_ENDPOINT_URL="https://cos.ap-shanghai.myqcloud.com",
    )
    def test_private_file_types_return_private_bucket_url(self):
        response = self.client.post(
            "/api/upload/credential/",
            {
                "file_type": FileAsset.FileType.CREDENTIAL,
                "file_name": "credential.pdf",
                "mime_type": "application/pdf",
                "size": 1024,
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(response.data["file_url"].startswith("https://private.example.com/"))
