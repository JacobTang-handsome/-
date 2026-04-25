import { API_BASE_URL, LOCAL_DEV_API_BASE_URL } from '../config';
import { callCloudContainer, canUseCloudContainer } from './cloud-container';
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

function doHttpRequest({ url, method, data, header }) {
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

async function requestViaHttp({ url, method, data, header }) {
  if (url.startsWith('http')) {
    return doHttpRequest({ url, method, data, header });
  }

  let response = null;
  let lastRequestError = null;

  for (const requestUrl of getCandidateUrls(url)) {
    try {
      response = await doHttpRequest({
        url: requestUrl,
        method,
        data,
        header,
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

  return response;
}

async function executeRequest({ url, method, data, header }) {
  if (canUseCloudContainer() && !url.startsWith('http')) {
    return callCloudContainer({
      path: url,
      method,
      data,
      header,
    });
  }

  return requestViaHttp({ url, method, data, header });
}

async function refreshAccessToken() {
  if (refreshPromise) return refreshPromise;

  const refreshToken = getRefreshToken();
  if (!refreshToken) {
    throw new Error('No refresh token');
  }

  refreshPromise = (async () => {
    const res = await executeRequest({
      url: '/api/auth/token/refresh/',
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

    throw new Error(`Refresh failed: ${res.statusCode}`);
  })().finally(() => {
    refreshPromise = null;
  });

  return refreshPromise;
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
      return '鏈嶅姟鍣ㄥ紑灏忓樊浜嗭紝璇风◢鍚庡啀璇?';
    }
    return text.length > 120 ? `${text.slice(0, 117)}...` : text;
  };

  if (typeof payload === 'string' && payload.trim()) {
    return normalizeTextError(payload);
  }
  if (payload?.detail) {
    return normalizeTextError(payload.detail) || '璇锋眰澶辫触锛岃绋嶅悗鍐嶈瘯';
  }
  if (payload?.message) {
    return normalizeTextError(payload.message) || '璇锋眰澶辫触锛岃绋嶅悗鍐嶈瘯';
  }
  if (payload?.errors && typeof payload.errors === 'object') {
    const firstKey = Object.keys(payload.errors)[0];
    const firstValue = payload.errors[firstKey];
    if (Array.isArray(firstValue) && firstValue.length) {
      return normalizeTextError(firstValue[0]) || '璇锋眰澶辫触锛岃绋嶅悗鍐嶈瘯';
    }
    if (firstValue) {
      return normalizeTextError(firstValue) || '璇锋眰澶辫触锛岃绋嶅悗鍐嶈瘯';
    }
  }
  return `Request failed: ${response?.statusCode || 'unknown'}`;
}

/**
 * Wrap requests with JWT injection and one retry after refresh.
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

  let response = await executeRequest({
    url,
    method,
    data,
    header: makeHeaders(),
  });

  if (response.statusCode === 401) {
    try {
      await refreshAccessToken();
      response = await executeRequest({
        url,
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

  throw new Error(extractErrorMessage(response));
}
