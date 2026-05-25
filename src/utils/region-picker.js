import regions from "@/data/regions/china.json";
import shenzhenSubway from "@/data/subway/shenzhen.json";
import guangzhouSubway from "@/data/subway/guangzhou.json";
import shanghaiSubway from "@/data/subway/shanghai.json";

const subwayMap = {
  深圳市: shenzhenSubway,
  广州市: guangzhouSubway,
  上海市: shanghaiSubway,
};

export function getProvinceOptions() {
  return regions.map((item) => item.name);
}

export function getCityOptions(provinceName) {
  const province = regions.find((item) => item.name === provinceName);
  return province?.cities?.map((item) => item.name) || [];
}

export function getDistrictOptions(provinceName, cityName) {
  const province = regions.find((item) => item.name === provinceName);
  const city = province?.cities?.find((item) => item.name === cityName);
  return city?.districts?.map((item) => item.name) || [];
}

export function getSubwayOptions(cityName) {
  const payload = subwayMap[cityName];
  if (!payload) return [];

  return payload.lines.flatMap((line) => (
    line.stations.map((station) => ({
      label: `${station} / ${line.name}号线`,
      station,
      line: line.name,
    }))
  ));
}

export function buildRegionText(location) {
  const parts = [
    location?.province,
    location?.city,
    location?.district,
    location?.street,
    location?.subway_station
      ? `${location.subway_station}${location.subway_line ? `(${location.subway_line}号线)` : ""}`
      : "",
    location?.location_text,
  ].filter(Boolean);
  return parts.join(" / ");
}

export function createEmptyLocation() {
  return {
    province: "",
    city: "",
    district: "",
    street: "",
    subway_station: "",
    subway_line: "",
    location_text: "",
  };
}
