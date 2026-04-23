from rest_framework import permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView

from .services import (
    LocationServiceConfigError,
    LocationServiceError,
    reverse_geocode,
    search_locations,
)


class ReverseGeocodeView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        try:
            latitude = float(request.data.get("latitude"))
            longitude = float(request.data.get("longitude"))
        except (TypeError, ValueError):
            return Response({"detail": "Latitude and longitude are required."}, status=status.HTTP_400_BAD_REQUEST)

        try:
            return Response(reverse_geocode(latitude, longitude))
        except LocationServiceConfigError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_503_SERVICE_UNAVAILABLE)
        except LocationServiceError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)


class LocationSearchView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        keyword = (request.query_params.get("keyword") or "").strip()
        if not keyword:
            return Response({"detail": "Keyword is required."}, status=status.HTTP_400_BAD_REQUEST)

        latitude = request.query_params.get("latitude")
        longitude = request.query_params.get("longitude")
        try:
            lat_value = float(latitude) if latitude not in (None, "") else None
            lng_value = float(longitude) if longitude not in (None, "") else None
        except (TypeError, ValueError):
            return Response({"detail": "Latitude/longitude are invalid."}, status=status.HTTP_400_BAD_REQUEST)

        try:
            return Response(search_locations(keyword, latitude=lat_value, longitude=lng_value))
        except LocationServiceConfigError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_503_SERVICE_UNAVAILABLE)
        except LocationServiceError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)

