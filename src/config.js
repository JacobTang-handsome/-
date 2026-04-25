const envApiBaseUrl = import.meta.env.VITE_API_BASE_URL?.trim();
const envUseCloudContainer = import.meta.env.VITE_USE_WECHAT_CLOUD_CONTAINER?.trim();
const envCloudServiceName = import.meta.env.VITE_WECHAT_CLOUD_SERVICE_NAME?.trim();
const envCloudEnvId = import.meta.env.VITE_WECHAT_CLOUD_ENV_ID?.trim();

function envFlag(value, defaultValue) {
  if (!value) return defaultValue;
  return !['0', 'false', 'no', 'off'].includes(value.toLowerCase());
}

// Default to localhost for desktop preview, but allow local env overrides for
// LAN real-device debugging or a deployed backend.
export const API_BASE_URL = envApiBaseUrl || 'http://127.0.0.1:8000';
export const LOCAL_DEV_API_BASE_URL = 'http://127.0.0.1:8000';

// Prefer WeChat cloud hosting internal access for the mini program runtime.
export const USE_WECHAT_CLOUD_CONTAINER = envFlag(envUseCloudContainer, true);
export const WECHAT_CLOUD_SERVICE_NAME = envCloudServiceName || 'django-1j7i';
export const WECHAT_CLOUD_ENV_ID = envCloudEnvId || '';
