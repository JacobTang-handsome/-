import { API_BASE_URL } from '../config';
import { clearTokens, getAccessToken, getRefreshToken, setTokens } from './token';

let refreshPromise = null;

async function refreshAccessToken() {
  if (refreshPromise) return refreshPromise;

  const refreshToken = getRefreshToken();
  if (!refreshToken) {
    throw new Error('No refresh token');
  }

  refreshPromise = new Promise((resolve, reject) => {
    uni.request({
      url: `${API_BASE_URL}/api/auth/token/refresh/`,
      method: 'POST',
      header: {
        'content-type': 'application/json',
      },
      data: { refresh: refreshToken },
      success: (res) => {
        if (res.statusCode >= 200 && res.statusCode < 300 && res.data) {
          setTokens(res.data);
          resolve(res.data);
        } else {
          reject(new Error(`Refresh failed: ${res.statusCode}`));
        }
      },
      fail: (err) => reject(err),
    });
  }).finally(() => {
    refreshPromise = null;
  });

  return refreshPromise;
}

function doRequest({ url, method, data, header }) {
  return new Promise((resolve, reject) => {
    uni.request({
      url,
      method,
      data,
      header,
      success: (res) => resolve(res),
      fail: (err) => reject(err),
    });
  });
}

/**
 * request 封装示例
 * - 自动注入 Authorization: Bearer <access_token>
 * - 401 时调用 refresh 接口并重试一次
 */
export async function request(options) {
  const {
    url, // e.g. '/api/users/me/'
    method = 'GET',
    data = {},
    header = {},
  } = options;

  const fullUrl = url.startsWith('http') ? url : `${API_BASE_URL}${url.startsWith('/') ? '' : '/'}${url}`;

  const makeHeaders = () => {
    const access = getAccessToken();
    const h = { ...header };
    if (access) h.Authorization = `Bearer ${access}`;
    // 默认 JSON；若未来需要上传文件，可在 options.header 或通过不同封装处理
    if (method !== 'GET' && !h['content-type'] && !h['Content-Type']) {
      h['content-type'] = 'application/json';
    }
    return h;
  };

  // 先带 access 发一次
  let res = await doRequest({
    url: fullUrl,
    method,
    data,
    header: makeHeaders(),
  });

  // access 过期：无感 refresh + 重试
  if (res.statusCode === 401) {
    try {
      await refreshAccessToken();
      res = await doRequest({
        url: fullUrl,
        method,
        data,
        header: makeHeaders(),
      });
    } catch (e) {
      clearTokens();
      throw e;
    }
  }

  if (res.statusCode >= 200 && res.statusCode < 300) {
    return res.data;
  }

  throw new Error(`Request failed: ${res.statusCode}`);
}

// 使用示例：
// import { request } from '@/utils/request'
// const me = await request({ url: '/api/users/me/', method: 'GET' })

