from django.contrib.gis.geos import Point
from rest_framework import serializers


TENCENT_PROVIDER = "tencent"
LOCATION_SOURCES = {"current", "search"}


def clean_text(value):
    return value.strip() if isinstance(value, str) else ""


def serialize_point(point):
    if not point:
        return None
    return {
        "latitude": float(point.y),
        "longitude": float(point.x),
    }


def parse_location_dto(value):
    if not isinstance(value, dict):
        raise serializers.ValidationError("Location must be an object.")

    try:
        latitude = float(value.get("latitude"))
        longitude = float(value.get("longitude"))
    except (TypeError, ValueError):
        raise serializers.ValidationError("Location latitude/longitude are invalid.")

    if not -90 <= latitude <= 90:
        raise serializers.ValidationError("Location latitude is out of range.")
    if not -180 <= longitude <= 180:
        raise serializers.ValidationError("Location longitude is out of range.")

    text = clean_text(value.get("text"))
    poi_name = clean_text(value.get("poi_name"))
    address = clean_text(value.get("address"))
    source = clean_text(value.get("source")) or "search"
    provider = clean_text(value.get("provider")) or TENCENT_PROVIDER

    if not text:
        raise serializers.ValidationError("Location text is required.")
    if not address:
        raise serializers.ValidationError("Location address is required.")
    if source not in LOCATION_SOURCES:
        raise serializers.ValidationError("Location source is invalid.")
    if provider != TENCENT_PROVIDER:
        raise serializers.ValidationError("Location provider is invalid.")

    return {
        "latitude": latitude,
        "longitude": longitude,
        "text": text,
        "poi_name": poi_name,
        "address": address,
        "source": source,
        "provider": provider,
    }


def apply_location_dto(instance, payload):
    if not payload:
        return instance

    instance.location = Point(payload["longitude"], payload["latitude"], srid=4326)
    instance.location_text = payload["text"]
    instance.location_poi_name = payload["poi_name"]
    instance.location_address = payload["address"]
    instance.location_source = payload["source"]
    instance.location_provider = payload["provider"]
    return instance

