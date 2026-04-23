import { request } from '../utils/request';

export async function getMe() {
  return request({
    url: '/api/users/me/',
    method: 'GET',
  });
}

export async function getPublicPlatformSettings() {
  return request({
    url: '/api/public/platform-settings/',
    method: 'GET',
  });
}
