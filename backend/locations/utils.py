from django.contrib.gis.geos import Point
from rest_framework import serializers


def clean_text(value):
    return value.strip() if isinstance(value, str) else ""


def serialize_point(point):
    if not point:
        return None
    return {
        "latitude": float(point.y),
        "longitude": float(point.x),
    }


def serialize_location(instance):
    payload = {
        "province": clean_text(getattr(instance, "location_province", "")),
        "city": clean_text(getattr(instance, "location_city", "")),
        "district": clean_text(getattr(instance, "location_district", "")),
        "street": clean_text(getattr(instance, "location_street", "")),
        "subway_station": clean_text(getattr(instance, "location_subway_station", "")),
        "subway_line": clean_text(getattr(instance, "location_subway_line", "")),
        "location_text": clean_text(getattr(instance, "location_text", "")),
    }
    point = serialize_point(getattr(instance, "location", None))
    if point:
        payload.update(point)
    return payload


def _parse_optional_coordinate(value, *, field_name, min_value, max_value):
    if value in (None, ""):
        return None
    try:
        parsed = float(value)
    except (TypeError, ValueError):
        raise serializers.ValidationError(f"Location {field_name} is invalid.")
    if not min_value <= parsed <= max_value:
        raise serializers.ValidationError(f"Location {field_name} is out of range.")
    return parsed


def parse_location_dto(value):
    if not isinstance(value, dict):
        raise serializers.ValidationError("Location must be an object.")

    province = clean_text(value.get("province"))
    city = clean_text(value.get("city"))
    district = clean_text(value.get("district"))
    street = clean_text(value.get("street"))
    subway_station = clean_text(value.get("subway_station"))
    subway_line = clean_text(value.get("subway_line"))
    location_text = clean_text(value.get("location_text") or value.get("text"))
    latitude = _parse_optional_coordinate(
        value.get("latitude"),
        field_name="latitude",
        min_value=-90,
        max_value=90,
    )
    longitude = _parse_optional_coordinate(
        value.get("longitude"),
        field_name="longitude",
        min_value=-180,
        max_value=180,
    )

    if not province:
        raise serializers.ValidationError("Location province is required.")
    if not city:
        raise serializers.ValidationError("Location city is required.")
    if not district:
        raise serializers.ValidationError("Location district is required.")
    if not location_text:
        raise serializers.ValidationError("Location text is required.")
    if (latitude is None) != (longitude is None):
        raise serializers.ValidationError("Location latitude and longitude must be provided together.")

    return {
        "province": province,
        "city": city,
        "district": district,
        "street": street,
        "subway_station": subway_station,
        "subway_line": subway_line,
        "location_text": location_text,
        "latitude": latitude,
        "longitude": longitude,
    }


def apply_location_dto(instance, payload):
    if not payload:
        return instance

    latitude = payload.get("latitude")
    longitude = payload.get("longitude")
    if latitude is not None and longitude is not None:
        instance.location = Point(longitude, latitude, srid=4326)
    else:
        instance.location = None

    instance.location_province = payload["province"]
    instance.location_city = payload["city"]
    instance.location_district = payload["district"]
    instance.location_street = payload["street"]
    instance.location_subway_station = payload["subway_station"]
    instance.location_subway_line = payload["subway_line"]
    instance.location_text = payload["location_text"]
    return instance
