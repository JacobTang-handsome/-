import { API_BASE_URL, APP_ENV } from "@/config";

const IMAGE_DEBUG_ENABLED =
  APP_ENV !== "production" || import.meta.env.VITE_DEBUG_IMAGE_URLS === "true";

function getRuntimeInfo() {
  let platform = "";
  let uniPlatform = "";

  try {
    platform = uni.getSystemInfoSync()?.platform || "";
  } catch {
    platform = "";
  }

  try {
    uniPlatform = typeof process !== "undefined" ? process.env?.UNI_PLATFORM || "" : "";
  } catch {
    uniPlatform = "";
  }

  return {
    appEnv: APP_ENV,
    apiBaseUrl: API_BASE_URL,
    platform,
    uniPlatform,
    isDevtools: platform === "devtools",
  };
}

function joinBaseUrl(path) {
  return `${API_BASE_URL.replace(/\/$/, "")}/${String(path || "").replace(/^\//, "")}`;
}

export function debugImageUrl(label, rawUrl, normalizedUrl, extra = {}) {
  if (!IMAGE_DEBUG_ENABLED) return;

  console.log("[image-url]", {
    label,
    rawUrl,
    normalizedUrl,
    ...getRuntimeInfo(),
    ...extra,
  });
}

export function normalizeImageUrl(rawUrl, options = {}) {
  const label = options.label || "image";
  const raw = String(rawUrl || "").trim();

  if (!raw) {
    debugImageUrl(label, rawUrl, "", { reason: "empty" });
    return "";
  }

  if (
    raw.startsWith("https://") ||
    raw.startsWith("wxfile://") ||
    raw.startsWith("cloud://") ||
    raw.startsWith("data:image") ||
    raw.startsWith("blob:")
  ) {
    debugImageUrl(label, rawUrl, raw, { reason: "absolute-or-runtime" });
    return raw;
  }

  if (raw.startsWith("http://")) {
    console.warn("[image-url] insecure image url may fail on real devices", {
      label,
      rawUrl: raw,
      ...getRuntimeInfo(),
    });
    debugImageUrl(label, rawUrl, raw, { reason: "insecure-http" });
    return raw;
  }

  if (raw.startsWith("/static/") || raw.startsWith("static/")) {
    const normalized = raw.startsWith("/") ? raw : `/${raw}`;
    debugImageUrl(label, rawUrl, normalized, { reason: "static" });
    return normalized;
  }

  const normalized = joinBaseUrl(raw);
  debugImageUrl(label, rawUrl, normalized, { reason: "api-relative" });
  return normalized;
}
