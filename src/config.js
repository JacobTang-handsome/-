const envApiBaseUrl = import.meta.env.VITE_API_BASE_URL?.trim();
const envUseCloudContainer = import.meta.env.VITE_USE_WECHAT_CLOUD_CONTAINER?.trim();
const envCloudServiceName = import.meta.env.VITE_WECHAT_CLOUD_SERVICE_NAME?.trim();
const envCloudEnvId = import.meta.env.VITE_WECHAT_CLOUD_ENV_ID?.trim();

function envFlag(value, defaultValue) {
  if (!value) return defaultValue;
  return !['0', 'false', 'no', 'off'].includes(value.toLowerCase());
}

// Default to the deployed API so non-local builds and devtools do not fall back
// to an unreachable loopback address.
export const API_BASE_URL = envApiBaseUrl || 'https://api.ygtutor.cn';
export const LOCAL_DEV_API_BASE_URL = envApiBaseUrl || 'https://api.ygtutor.cn';

// Prefer WeChat cloud hosting internal access for the mini program runtime.
export const USE_WECHAT_CLOUD_CONTAINER = envFlag(envUseCloudContainer, true);
export const WECHAT_CLOUD_SERVICE_NAME = envCloudServiceName || 'django-1j7i';
export const WECHAT_CLOUD_ENV_ID = envCloudEnvId || '';
