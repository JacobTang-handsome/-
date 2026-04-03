const ACCESS_TOKEN_KEY = 'access_token';
const REFRESH_TOKEN_KEY = 'refresh_token';

export function getAccessToken() {
  try {
    return uni.getStorageSync(ACCESS_TOKEN_KEY);
  } catch (e) {
    return null;
  }
}

export function getRefreshToken() {
  try {
    return uni.getStorageSync(REFRESH_TOKEN_KEY);
  } catch (e) {
    return null;
  }
}

export function setTokens(tokens) {
  // 后端 SimpleJWT 默认字段：access / refresh
  try {
    if (tokens && tokens.access) uni.setStorageSync(ACCESS_TOKEN_KEY, tokens.access);
    if (tokens && tokens.refresh) uni.setStorageSync(REFRESH_TOKEN_KEY, tokens.refresh);
  } catch (e) {
    // ignore
  }
}

export function clearTokens() {
  try {
    uni.removeStorageSync(ACCESS_TOKEN_KEY);
    uni.removeStorageSync(REFRESH_TOKEN_KEY);
  } catch (e) {
    // ignore
  }
}

