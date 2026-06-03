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

export async function phoneLogin(phone, code, role, referralCode = '', profile = {}) {
  return request({
    url: '/api/auth/phone/login/',
    method: 'POST',
    data: {
      phone,
      code,
      role,
      referral_code: referralCode || undefined,
      real_name: profile.real_name || undefined,
      employer_identity: profile.employer_identity || undefined,
    },
  });
}

export async function wechatLogin(code, role, referralCode = '') {
  return request({
    url: '/api/auth/wechat/',
    method: 'POST',
    data: { code, role, referral_code: referralCode || undefined },
  });
}

export async function wechatBind(bindToken, phone, code, referralCode = '') {
  return request({
    url: '/api/auth/wechat/bind/',
    method: 'POST',
    data: {
      bind_token: bindToken,
      phone,
      code,
      referral_code: referralCode || undefined,
    },
  });
}

export async function linkWeChat(code) {
  return request({
    url: '/api/auth/wechat/link/',
    method: 'POST',
    data: { code },
  });
}
