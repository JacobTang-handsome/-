import { request } from '../utils/request';

export async function wechatLogin(code) {
  // POST /api/auth/wechat/
  return request({
    url: '/api/auth/wechat/',
    method: 'POST',
    data: { code },
  });
}

