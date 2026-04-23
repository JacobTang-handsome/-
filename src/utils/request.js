import { API_BASE_URL, LOCAL_DEV_API_BASE_URL } from '../config';
import { clearTokens, getAccessToken, getRefreshToken, setTokens } from './token';

let refreshPromise = null;
let resolvedDevtoolsBaseUrl = '';

function isWeChatDevtools() {
  try {
    return uni.getSystemInfoSync()?.platform === 'devtools';
  } catch {
    return false;
  }
}

function buildUrl(baseUrl, path) {
  return `${baseUrl}${path.startsWith('/') ? '' : '/'}${path}`;
}

function getOrderedBaseUrls() {
  if (!isWeChatDevtools() || API_BASE_URL === LOCAL_DEV_API_BASE_URL) {
    return [API_BASE_URL];
  }

  const preferredBaseUrl = resolvedDevtoolsBaseUrl || LOCAL_DEV_API_BASE_URL;
  const fallbackBaseUrl = preferredBaseUrl === LOCAL_DEV_API_BASE_URL
    ? API_BASE_URL
    : LOCAL_DEV_API_BASE_URL;

  return [preferredBaseUrl, fallbackBaseUrl];
}

function getCandidateUrls(url) {
  if (url.startsWith('http')) {
    return [url];
  }

  return [...new Set(getOrderedBaseUrls().map((baseUrl) => buildUrl(baseUrl, url)))];
}

function recordResolvedBaseUrl(requestUrl) {
  if (!isWeChatDevtools()) return;

  const matchedBaseUrl = getOrderedBaseUrls().find((baseUrl) => requestUrl.startsWith(baseUrl));
  if (matchedBaseUrl) {
    resolvedDevtoolsBaseUrl = matchedBaseUrl;
  }
}

async function refreshAccessToken() {
  if (refreshPromise) return refreshPromise;

  const refreshToken = getRefreshToken();
  if (!refreshToken) {
    throw new Error('No refresh token');
  }

  refreshPromise = (async () => {
    let lastError = null;

    for (const refreshUrl of getCandidateUrls('/api/auth/token/refresh/')) {
      try {
        const res = await doRequest({
          url: refreshUrl,
          method: 'POST',
          data: { refresh: refreshToken },
          header: {
            'content-type': 'application/json',
          },
        });

        if (res.statusCode >= 200 && res.statusCode < 300 && res.data) {
          setTokens(res.data);
          return res.data;
        }

        lastError = new Error(`Refresh failed: ${res.statusCode}`);
      } catch (error) {
        lastError = error;
      }
    }

    throw lastError || new Error('Refresh failed');
  })().finally(() => {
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

function extractErrorMessage(response) {
  const payload = response?.data;
  const normalizeTextError = (value) => {
    const text = String(value || '').trim();
    if (!text) return '';
    const lowered = text.toLowerCase();
    if (
      lowered.includes('<!doctype html') ||
      lowered.includes('<html') ||
      lowered.includes('<body') ||
      lowered.includes('traceback') ||
      lowered.includes('django')
    ) {
      return '服务器开小差了，请稍后再试';
    }
    return text.length > 120 ? `${text.slice(0, 117)}...` : text;
  };

  if (typeof payload === 'string' && payload.trim()) {
    return normalizeTextError(payload);
  }
  if (payload?.detail) {
    return normalizeTextError(payload.detail) || '请求失败，请稍后再试';
  }
  if (payload?.message) {
    return normalizeTextError(payload.message) || '请求失败，请稍后再试';
  }
  if (payload?.errors && typeof payload.errors === 'object') {
    const firstKey = Object.keys(payload.errors)[0];
    const firstValue = payload.errors[firstKey];
    if (Array.isArray(firstValue) && firstValue.length) {
      return normalizeTextError(firstValue[0]) || '请求失败，请稍后再试';
    }
    if (firstValue) {
      return normalizeTextError(firstValue) || '请求失败，请稍后再试';
    }
  }
  return `Request failed: ${response?.statusCode || 'unknown'}`;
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

  let response = null;
  let lastRequestError = null;
  const candidateUrls = getCandidateUrls(url);

  for (const requestUrl of candidateUrls) {
    try {
      response = await doRequest({
        url: requestUrl,
        method,
        data,
        header: makeHeaders(),
      });
      recordResolvedBaseUrl(requestUrl);
      break;
    } catch (error) {
      lastRequestError = error;
    }
  }

  if (!response) {
    throw lastRequestError || new Error('Network request failed');
  }

  if (response.statusCode === 401) {
    try {
      await refreshAccessToken();

      let retriedResponse = null;
      let retryError = null;
      for (const requestUrl of candidateUrls) {
        try {
          retriedResponse = await doRequest({
            url: requestUrl,
            method,
            data,
            header: makeHeaders(),
          });
          recordResolvedBaseUrl(requestUrl);
          break;
        } catch (error) {
          retryError = error;
        }
      }

      if (!retriedResponse) {
        throw retryError || new Error('Retry request failed');
      }

      response = retriedResponse;
    } catch (error) {
      clearTokens();
      throw error;
    }
  }

  if (response.statusCode >= 200 && response.statusCode < 300) {
    return response.data;
  }

  throw new Error(extractErrorMessage(response));
}
