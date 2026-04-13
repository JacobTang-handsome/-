import { request } from '../utils/request';

export async function wechatLogin(code, role) {
  return request({
    url: '/api/auth/wechat/',
    method: 'POST',
    data: { code, role },
  });
}
