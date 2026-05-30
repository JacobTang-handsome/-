const envApiBaseUrl = import.meta.env.VITE_API_BASE_URL?.trim();
const envUseCloudContainer = import.meta.env.VITE_USE_WECHAT_CLOUD_CONTAINER?.trim();
const envCloudServiceName = import.meta.env.VITE_WECHAT_CLOUD_SERVICE_NAME?.trim();
const envCloudEnvId = import.meta.env.VITE_WECHAT_CLOUD_ENV_ID?.trim();

function envFlag(value, defaultValue) {
  if (!value) return defaultValue;
  return !['0', 'false', 'no', 'off'].includes(value.toLowerCase());
}

export const APP_ENV = import.meta.env.VITE_APP_ENV?.trim() || 'development';

const API_BASE_URLS = {
  development: 'https://api.ygtutor.cn/dev-api',
  production: 'https://api.ygtutor.cn',
};

export const API_BASE_URL =
  envApiBaseUrl || API_BASE_URLS[APP_ENV] || API_BASE_URLS.development;

export const LOCAL_DEV_API_BASE_URL = API_BASE_URLS.development;

const defaultUseCloudContainer = APP_ENV === 'production';

export const USE_WECHAT_CLOUD_CONTAINER = envFlag(
  envUseCloudContainer,
  defaultUseCloudContainer
);

export const WECHAT_CLOUD_SERVICE_NAME = envCloudServiceName || 'django-1j7i';
export const WECHAT_CLOUD_ENV_ID = envCloudEnvId || '';
