import { request } from "../utils/request";

function buildQuery(params = {}) {
  const qs = Object.keys(params)
    .filter((key) => params[key] !== undefined && params[key] !== null && params[key] !== "")
    .map((key) => `${encodeURIComponent(key)}=${encodeURIComponent(params[key])}`)
    .join("&");
  return qs ? `?${qs}` : "";
}

export async function reverseGeocodeLocation(payload) {
  return request({
    url: "/api/v1/locations/reverse-geocode/",
    method: "POST",
    data: payload,
  });
}

export async function searchLocations(params = {}) {
  return request({
    url: `/api/v1/locations/search/${buildQuery(params)}`,
    method: "GET",
  });
}
