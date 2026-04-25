import {
  USE_WECHAT_CLOUD_CONTAINER,
  WECHAT_CLOUD_ENV_ID,
  WECHAT_CLOUD_SERVICE_NAME,
} from '../config';

let cloudInitPromise = null;

function getWxCloud() {
  if (typeof wx === 'undefined') return null;
  return wx.cloud || null;
}

export function canUseCloudContainer() {
  const cloud = getWxCloud();
  return !!(
    USE_WECHAT_CLOUD_CONTAINER &&
    cloud &&
    typeof cloud.init === 'function' &&
    typeof cloud.callContainer === 'function'
  );
}

export async function ensureCloudContainerReady() {
  if (!canUseCloudContainer()) return false;

  if (!WECHAT_CLOUD_SERVICE_NAME) {
    throw new Error('Missing VITE_WECHAT_CLOUD_SERVICE_NAME for cloud container access.');
  }

  if (cloudInitPromise) return cloudInitPromise;

  const cloud = getWxCloud();
  cloudInitPromise = Promise.resolve(
    cloud.init({
      traceUser: true,
      ...(WECHAT_CLOUD_ENV_ID ? { env: WECHAT_CLOUD_ENV_ID } : {}),
    })
  )
    .then(() => true)
    .catch((error) => {
      cloudInitPromise = null;
      throw error;
    });

  return cloudInitPromise;
}

export async function callCloudContainer({ path, method = 'GET', data, header = {} }) {
  if (!path || !path.startsWith('/')) {
    throw new Error(`Cloud container request path must start with "/": ${path || '<empty>'}`);
  }

  await ensureCloudContainerReady();

  const cloud = getWxCloud();
  const response = await cloud.callContainer({
    ...(WECHAT_CLOUD_ENV_ID ? { config: { env: WECHAT_CLOUD_ENV_ID } } : {}),
    path,
    method,
    header: {
      ...header,
      'X-WX-SERVICE': WECHAT_CLOUD_SERVICE_NAME,
    },
    ...(data === undefined ? {} : { data }),
  });

  return {
    statusCode: response?.statusCode ?? 200,
    header: response?.header || {},
    data: response?.data ?? response?.result ?? null,
  };
}
