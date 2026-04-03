import { request } from '../utils/request';

export async function getMe() {
  return request({
    url: '/api/users/me/',
    method: 'GET',
  });
}

