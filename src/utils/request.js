import { API_BASE_URL, APP_ENV, LOCAL_DEV_API_BASE_URL } from '../config';
import { callCloudContainer, canUseCloudContainer } from './cloud-container';
import { clearTokens, getAccessToken, getRefreshToken, setTokens } from './token';

let refreshPromise = null;
let resolvedDevtoolsBaseUrl = '';
const REQUEST_TIMEOUT_MS = 15000;
const ERROR_MESSAGE_MAP = new Map([
  ['Network request failed', '网络请求失败，请检查网络后重试'],
  ['No refresh token', '登录状态已失效，请重新登录'],
  ['Verification code expired or not found.', '验证码已失效或不存在，请重新获取'],
  ['Verification code attempt limit exceeded.', '验证码输入次数过多，请重新获取'],
  ['Invalid verification code.', '验证码不正确'],
  ['This phone number is already bound to another account.', '该手机号已绑定其他账号'],
  ['This WeChat account is already bound to another account.', '该微信已绑定其他账号'],
  ['This WeChat account and phone number are already bound to different accounts.', '该微信和手机号分别绑定了不同账号，请更换后重试'],
  ['Invalid or expired bind token.', '绑定凭证无效或已过期，请重新发起绑定'],
  ['WeChat Mini Program credentials are not configured.', '微信登录暂不可用，请稍后再试'],
  ['WeChat access token request failed.', '微信授权服务暂时不可用，请稍后再试'],
  ['WeChat phone authorization failed.', '微信手机号授权失败，请重试'],
  ['WeChat login is currently disabled.', '当前未开放微信登录'],
  ['wechat login failed', '微信登录失败，请重试'],
  ['missing bind_token', '缺少绑定凭证，请重新发起绑定'],
  ['missing phone', '请输入手机号'],
  ['missing code', '请输入验证码'],
  ['missing phone_code', '缺少微信手机号授权，请重新获取'],
]);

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

function redactHeaders(header = {}) {
  const headers = { ...(header || {}) };
  if (headers.Authorization) {
    const token = String(headers.Authorization);
    headers.Authorization = token.length > 18 ? `${token.slice(0, 18)}...` : 'Bearer ...';
  }
  return headers;
}

function getOrderedBaseUrls() {
  if (!isWeChatDevtools() || API_BASE_URL === LOCAL_DEV_API_BASE_URL) {
    return [API_BASE_URL];
  }

  const preferredBaseUrl = resolvedDevtoolsBaseUrl || API_BASE_URL;
  const fallbackBaseUrl = preferredBaseUrl === API_BASE_URL
    ? LOCAL_DEV_API_BASE_URL
    : API_BASE_URL;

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
    const startedAt = Date.now();
    console.log('[request] start', {
      appEnv: APP_ENV,
      apiBaseUrl: API_BASE_URL,
      url,
      method,
      headers: redactHeaders(header),
      timeout: REQUEST_TIMEOUT_MS,
      data,
    });
    uni.request({
      url,
      method,
      data,
      header,
      timeout: REQUEST_TIMEOUT_MS,
      success: (res) => {
        console.log('[request] success', {
          appEnv: APP_ENV,
          apiBaseUrl: API_BASE_URL,
          url,
          method,
          statusCode: res?.statusCode,
          responseBody: res?.data,
          durationMs: Date.now() - startedAt,
        });
        resolve(res);
      },
      fail: (err) => {
        console.error('[request] fail', {
          appEnv: APP_ENV,
          apiBaseUrl: API_BASE_URL,
          url,
          method,
          headers: redactHeaders(header),
          durationMs: Date.now() - startedAt,
          error: err,
        });
        reject(err);
      },
    });
  });
}

async function requestViaHttp({ url, method, data, header }) {
  if (url.startsWith('http')) {
    return doHttpRequest({ url, method, data, header });
  }

  let response = null;
  let lastRequestError = null;
  const candidateUrls = getCandidateUrls(url);

  console.log('[request] candidates', {
    appEnv: APP_ENV,
    originalUrl: url,
    method,
    candidateUrls,
    apiBaseUrl: API_BASE_URL,
    localDevApiBaseUrl: LOCAL_DEV_API_BASE_URL,
    isDevtools: isWeChatDevtools(),
  });

  for (const requestUrl of candidateUrls) {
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
    throw lastRequestError || new Error('网络请求失败，请检查网络后重试');
  }

  return response;
}

async function executeRequest({ url, method, data, header }) {
  if (canUseCloudContainer() && !url.startsWith('http')) {
    console.log('[request] use cloud container', {
      url,
      method,
    });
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
    throw new Error('登录状态已失效，请重新登录');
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

    throw new Error(`请求失败（状态码 ${res.statusCode}）`);
  })().finally(() => {
    refreshPromise = null;
  });

  return refreshPromise;
}

function extractErrorMessage(response) {
  const payload = response?.data;
  const fallbackMessage = '请求失败，请稍后再试';
  const fieldLabels = {
    non_field_errors: '',
    detail: '',
    message: '',
    errors: '',
    phone: '手机号',
    code: '验证码',
    role: '身份',
    bind_token: '登录状态',
    phone_code: '微信手机号授权',
    login_code: '微信登录状态',
    referral_code: '邀请码',
    invite_code: '邀请码',
    email: '学校邮箱',
    title: '标题',
    content: '内容',
    contact: '联系方式',
    post: '帖子',
    subject: '科目',
    subject_tag: '科目标签',
    goal_text: '目标',
    location: '位置',
    selected_location: '位置',
    location_text: '详细地点',
    unlock_fee: '金额',
    score: '评分',
    order: '订单',
    reviewee: '评价对象',
    reported_user: '举报对象',
    target_user: '反馈对象',
    reason: '原因',
    reason_type: '举报原因',
    complaint_type: '反馈类型',
    evidence_urls: '凭证图片',
    school: '学校',
    major: '专业',
    current_grade: '年级',
    subject_tags: '授课科目',
    intro: '自我介绍',
    experience: '授课经历',
    teaching_years: '教龄',
    personality_traits: '性格特点',
    hobbies: '兴趣爱好',
    employer_identity: '身份',
    employer_student_grade: '学生年级',
    employer_target_subject: '目标科目',
    employer_budget_note: '预算',
    employer_requirements: '需求说明',
  };
  const normalizeTextError = (value) => {
    const text = String(value || '').trim();
    if (!text) return '';
    if (ERROR_MESSAGE_MAP.has(text)) {
      return ERROR_MESSAGE_MAP.get(text);
    }
    const lowered = text.toLowerCase();
    if (lowered.startsWith('refresh failed:')) {
      return '登录状态已失效，请重新登录';
    }
    if (lowered.startsWith('request failed:')) {
      const statusText = text.split(':').slice(1).join(':').trim() || 'unknown';
      return `请求失败（状态码 ${statusText}）`;
    }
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
  const formatFieldError = (field, message) => {
    const text = normalizeTextError(message);
    if (!text) return '';
    const label = fieldLabels[field] ?? field;
    return label ? `${label}: ${text}` : text;
  };
  const pickErrorMessage = (value, field = '') => {
    if (!value) return '';
    if (typeof value === 'string') {
      return formatFieldError(field, value);
    }
    if (Array.isArray(value)) {
      for (const item of value) {
        const message = pickErrorMessage(item, field);
        if (message) return message;
      }
      return '';
    }
    if (typeof value === 'object') {
      for (const key of ['detail', 'message', 'non_field_errors']) {
        if (value[key]) {
          const message = pickErrorMessage(value[key], key);
          if (message) return message;
        }
      }
      for (const key of Object.keys(value)) {
        const message = pickErrorMessage(value[key], key);
        if (message) return message;
      }
    }
    return '';
  };

  if (typeof payload === 'string' && payload.trim()) {
    return normalizeTextError(payload);
  }
  if (payload?.detail) {
    return pickErrorMessage(payload.detail, 'detail') || fallbackMessage;
  }
  if (payload?.message) {
    return pickErrorMessage(payload.message, 'message') || fallbackMessage;
  }
  if (payload?.errors && typeof payload.errors === 'object') {
    return pickErrorMessage(payload.errors, 'errors') || fallbackMessage;
  }
  const fieldMessage = pickErrorMessage(payload);
  if (fieldMessage) {
    return fieldMessage;
  }
  return `请求失败（状态码 ${response?.statusCode || 'unknown'}）`;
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

  console.log('[request] request()', {
    url,
    method,
    data,
    appEnv: APP_ENV,
    apiBaseUrl: API_BASE_URL,
  });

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

  const errorMessage = extractErrorMessage(response);
  console.error('[request] non-2xx response', {
    appEnv: APP_ENV,
    apiBaseUrl: API_BASE_URL,
    url,
    method,
    statusCode: response?.statusCode,
    data: response?.data,
    backendDetail: response?.data?.detail || response?.data?.message || '',
    extractedMessage: errorMessage,
  });
  throw new Error(errorMessage);
}
