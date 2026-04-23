import requests
from django.conf import settings

from .utils import TENCENT_PROVIDER


class LocationServiceError(Exception):
    pass


class LocationServiceConfigError(LocationServiceError):
    pass


def _strip_suffix(value):
    text = (value or "").strip()
    if not text:
        return ""
    for suffix in ("省", "市", "区", "县", "镇", "乡", "街道", "新区", "特别行政区", "自治州"):
        if text.endswith(suffix) and len(text) > len(suffix):
            return text[: -len(suffix)]
    return text


def _build_short_text(city="", district="", fallback=""):
    city_text = _strip_suffix(city)
    district_text = _strip_suffix(district)
    if city_text and district_text:
        if district_text.startswith(city_text):
            return district_text[:12]
        return f"{city_text}{district_text}"[:12]
    return (district_text or city_text or fallback)[:18]


def _pick_poi_name(result):
    address_reference = result.get("address_reference") or {}
    for key in ("landmark_l2", "landmark_l1", "business_area", "street_number"):
        current = address_reference.get(key) or {}
        title = (current.get("title") or "").strip()
        if title:
            return title

    for poi in result.get("pois") or []:
        title = (poi.get("title") or "").strip()
        if title:
            return title
    return ""


def _normalize_location(latitude, longitude, *, city="", district="", poi_name="", address="", source="search"):
    short_text = _build_short_text(city=city, district=district, fallback=poi_name or address)
    return {
        "latitude": float(latitude),
        "longitude": float(longitude),
        "text": short_text,
        "poi_name": (poi_name or "").strip(),
        "address": (address or "").strip(),
        "source": source,
        "provider": TENCENT_PROVIDER,
    }


def _request_tencent(path, params):
    key = (getattr(settings, "TENCENT_MAP_KEY", "") or "").strip()
    if not key:
        raise LocationServiceConfigError("Tencent map key is not configured.")

    timeout = getattr(settings, "TENCENT_MAP_TIMEOUT_SECONDS", 6)
    try:
        response = requests.get(
            f"https://apis.map.qq.com{path}",
            params={**params, "key": key},
            timeout=timeout,
        )
        response.raise_for_status()
        payload = response.json()
    except requests.RequestException as exc:
        raise LocationServiceError("Tencent location service is unavailable.") from exc
    except ValueError as exc:
        raise LocationServiceError("Tencent location service returned invalid data.") from exc

    if payload.get("status") != 0:
        message = payload.get("message") or "Tencent location service failed."
        raise LocationServiceError(message)
    return payload


def reverse_geocode(latitude, longitude):
    payload = _request_tencent(
        "/ws/geocoder/v1/",
        {
            "location": f"{latitude},{longitude}",
            "get_poi": 1,
            "poi_options": "policy=5",
        },
    )
    result = payload.get("result") or {}
    component = result.get("address_component") or {}
    address = (result.get("address") or "").strip()
    poi_name = _pick_poi_name(result)
    return _normalize_location(
        latitude=latitude,
        longitude=longitude,
        city=component.get("city") or component.get("province"),
        district=component.get("district"),
        poi_name=poi_name,
        address=address,
        source="current",
    )


def search_locations(keyword, latitude=None, longitude=None):
    keyword = (keyword or "").strip()
    if not keyword:
        return []

    if latitude is not None and longitude is not None:
        payload = _request_tencent(
            "/ws/place/v1/search",
            {
                "keyword": keyword,
                "boundary": f"nearby({latitude},{longitude},5000,1)",
                "orderby": "_distance",
                "page_size": 10,
            },
        )
        rows = payload.get("data") or []
        return [
            _normalize_location(
                latitude=item.get("location", {}).get("lat"),
                longitude=item.get("location", {}).get("lng"),
                city=item.get("ad_info", {}).get("city"),
                district=item.get("ad_info", {}).get("district"),
                poi_name=item.get("title"),
                address=item.get("address"),
                source="search",
            )
            for item in rows
            if item.get("location")
        ]

    payload = _request_tencent(
        "/ws/place/v1/suggestion",
        {
            "keyword": keyword,
            "region": "全国",
            "region_fix": 0,
            "policy": 1,
            "page_size": 10,
        },
    )
    rows = payload.get("data") or []
    return [
        _normalize_location(
            latitude=item.get("location", {}).get("lat"),
            longitude=item.get("location", {}).get("lng"),
            city=item.get("city"),
            district=item.get("district"),
            poi_name=item.get("title"),
            address=item.get("address"),
            source="search",
        )
        for item in rows
        if item.get("location")
    ]
