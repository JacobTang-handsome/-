import { request } from '../utils/request';

export async function requestPhoneCode(phone, purpose = 'login', bindToken = '') {
  return request({
    url: '/api/auth/phone/request-code/',
    method: 'POST',
    data: {
      phone,
      purpose,
      bind_token: bindToken || undefined,
    },
  });
}

export async function phoneLogin(phone, code, role) {
  return request({
    url: '/api/auth/phone/login/',
    method: 'POST',
    data: { phone, code, role },
  });
}

export async function wechatLogin(code, role) {
  return request({
    url: '/api/auth/wechat/',
    method: 'POST',
    data: { code, role },
  });
}

export async function wechatBind(bindToken, phone, code) {
  return request({
    url: '/api/auth/wechat/bind/',
    method: 'POST',
    data: {
      bind_token: bindToken,
      phone,
      code,
    },
  });
}
