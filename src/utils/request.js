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
 * Wrap `uni.request` with JWT injection and one retry after refresh.
 */
export async function request(options) {
  const {
    url,
    method = 'GET',
    data = {},
    header = {},
  } = options;

  const fullUrl = url.startsWith('http') ? url : `${API_BASE_URL}${url.startsWith('/') ? '' : '/'}${url}`;

  const makeHeaders = () => {
    const access = getAccessToken();
    const headers = { ...header };

    if (access) {
      headers.Authorization = `Bearer ${access}`;
    }

    if (method !== 'GET' && !headers['content-type'] && !headers['Content-Type']) {
      headers['content-type'] = 'application/json';
    }

    return headers;
  };

  let response = await doRequest({
    url: fullUrl,
    method,
    data,
    header: makeHeaders(),
  });

  if (response.statusCode === 401) {
    try {
      await refreshAccessToken();
      response = await doRequest({
        url: fullUrl,
        method,
        data,
        header: makeHeaders(),
      });
    } catch (error) {
      clearTokens();
      throw error;
    }
  }

  if (response.statusCode >= 200 && response.statusCode < 300) {
    return response.data;
  }

  throw new Error(`Request failed: ${response.statusCode}`);
}
