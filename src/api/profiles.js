import { request } from '../utils/request';

export async function getMyProfile() {
  return request({
    url: '/api/v1/user-profiles/',
    method: 'GET',
  });
}

export async function upsertMyProfile(payload) {
  const list = await getMyProfile();
  const rows = Array.isArray(list) ? list : list.results || [];

  if (rows.length > 0) {
    return request({
      url: `/api/v1/user-profiles/${rows[0].id}/`,
      method: 'PATCH',
      data: payload,
    });
  }

  return request({
    url: '/api/v1/user-profiles/',
    method: 'POST',
    data: payload,
  });
}

export async function getMyResume() {
  return request({
    url: '/api/v1/resumes/',
    method: 'GET',
  });
}

export async function upsertMyResume(payload) {
  const list = await getMyResume();
  const rows = Array.isArray(list) ? list : list.results || [];

  if (rows.length > 0) {
    return request({
      url: `/api/v1/resumes/${rows[0].id}/`,
      method: 'PATCH',
      data: payload,
    });
  }

  return request({
    url: '/api/v1/resumes/',
    method: 'POST',
    data: payload,
  });
}

export async function verifyChsi(payload) {
  return request({
    url: '/api/v1/resumes/verify_chsi/',
    method: 'POST',
    data: payload,
  });
}

export async function getPublicProfile(userId) {
  return request({
    url: `/api/v1/public-profiles/${userId}/`,
    method: 'GET',
  });
}
