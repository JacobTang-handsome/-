const EARTH_RADIUS_METERS = 6371000;

function invokeUniApi(name, options = {}) {
  return new Promise((resolve, reject) => {
    const api = uni?.[name];
    if (typeof api !== "function") {
      reject(new Error(`${name} is not available in this runtime.`));
      return;
    }

    api({
      ...options,
      success: resolve,
      fail: reject,
    });
  });
}

export function authorizeLocation() {
  return invokeUniApi("authorize", { scope: "scope.userLocation" }).catch(() => {
    throw new Error("定位权限未开启，请改用手动搜索地点");
  });
}

export function getCurrentLocation(options = {}) {
  return invokeUniApi("getLocation", {
    type: "gcj02",
    isHighAccuracy: true,
    ...options,
  }).catch(() => {
    throw new Error("没有拿到当前位置");
  });
}

export async function getCurrentCoordinates(options = {}) {
  const res = await getCurrentLocation(options);
  return {
    latitude: res.latitude,
    longitude: res.longitude,
  };
}

export async function getAuthorizedCurrentCoordinates(options = {}) {
  await authorizeLocation();
  return getCurrentCoordinates(options);
}

export function getDistanceMeters(from, to) {
  const fromLat = Number(from?.latitude);
  const fromLng = Number(from?.longitude);
  const toLat = Number(to?.latitude);
  const toLng = Number(to?.longitude);

  if (![fromLat, fromLng, toLat, toLng].every(Number.isFinite)) return null;

  const toRad = (value) => (value * Math.PI) / 180;
  const deltaLat = toRad(toLat - fromLat);
  const deltaLng = toRad(toLng - fromLng);
  const a =
    Math.sin(deltaLat / 2) ** 2 +
    Math.cos(toRad(fromLat)) * Math.cos(toRad(toLat)) * Math.sin(deltaLng / 2) ** 2;

  return 2 * EARTH_RADIUS_METERS * Math.atan2(Math.sqrt(a), Math.sqrt(1 - a));
}

export function sortByDistance(items = [], origin) {
  return [...items].sort((a, b) => {
    const aDistance = getDistanceMeters(origin, a);
    const bDistance = getDistanceMeters(origin, b);
    if (aDistance === null && bDistance === null) return 0;
    if (aDistance === null) return 1;
    if (bDistance === null) return -1;
    return aDistance - bDistance;
  });
}
