from unittest.mock import Mock, patch

from django.contrib.auth import get_user_model
from django.urls import reverse
from django.test import override_settings
from rest_framework import status
from rest_framework.test import APITestCase


User = get_user_model()


@override_settings(TENCENT_MAP_KEY="test-map-key")
class LocationApiTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="location-user",
            phone="13800000001",
            nickname="位置用户",
            role="employer",
            password="pass123456",
        )
        self.client.force_authenticate(self.user)

    @patch("locations.services.requests.get")
    def test_reverse_geocode_returns_normalized_location(self, mock_get):
        mock_get.return_value = Mock(
            status_code=200,
            raise_for_status=Mock(),
            json=Mock(
                return_value={
                    "status": 0,
                    "result": {
                        "address": "上海市浦东新区世纪大道100号",
                        "address_component": {
                            "city": "上海市",
                            "district": "浦东新区",
                        },
                        "address_reference": {
                            "landmark_l2": {"title": "环球金融中心"},
                        },
                    },
                }
            ),
        )

        response = self.client.post(
            reverse("location-reverse-geocode"),
            {"latitude": 31.2397, "longitude": 121.4998},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["provider"], "tencent")
        self.assertEqual(response.data["source"], "current")
        self.assertEqual(response.data["poi_name"], "环球金融中心")
        self.assertEqual(response.data["address"], "上海市浦东新区世纪大道100号")

    @patch("locations.services.requests.get")
    def test_search_locations_returns_normalized_candidates(self, mock_get):
        mock_get.return_value = Mock(
            status_code=200,
            raise_for_status=Mock(),
            json=Mock(
                return_value={
                    "status": 0,
                    "data": [
                        {
                            "title": "陆家嘴中心",
                            "address": "上海市浦东新区陆家嘴环路",
                            "city": "上海市",
                            "district": "浦东新区",
                            "location": {"lat": 31.2401, "lng": 121.5012},
                        }
                    ],
                }
            ),
        )

        response = self.client.get(reverse("location-search"), {"keyword": "陆家嘴"})

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]["poi_name"], "陆家嘴中心")
        self.assertEqual(response.data[0]["provider"], "tencent")
