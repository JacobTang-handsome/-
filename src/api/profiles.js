import { request } from '../utils/request';

export async function getMyProfile() {
  return request({
    url: '/api/v1/user-profiles/',
    method: 'GET',
  });
}

export async function upsertMyProfile(payload) {
  return request({
    url: '/api/v1/user-profiles/me/',
    method: 'PATCH',
    data: payload,
  });
}

export async function getMyResume() {
  return request({
    url: '/api/v1/resumes/me/',
    method: 'GET',
  });
}

export async function upsertMyResume(payload) {
  return request({
    url: '/api/v1/resumes/me/',
    method: 'PATCH',
    data: payload,
  });
}

export async function getPublicProfile(userId) {
  return request({
    url: `/api/v1/public-profiles/${userId}/`,
    method: 'GET',
  });
}
