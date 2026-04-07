import { request } from '../utils/request';

export async function listJobPosts(params = {}) {
  // DRF router: /api/v1/posts/
  const qs = Object.keys(params)
    .filter((k) => params[k] !== undefined && params[k] !== null && params[k] !== '')
    .map((k) => `${encodeURIComponent(k)}=${encodeURIComponent(params[k])}`)
    .join('&');

  return request({
    url: `/api/v1/posts/${qs ? `?${qs}` : ''}`,
    method: 'GET',
  });
}

export async function createJobPost(payload) {
  return request({
    url: '/api/v1/posts/',
    method: 'POST',
    data: payload,
  });
}

export async function listMyPosts() {
  return request({
    url: '/api/v1/posts/?mine=1',
    method: 'GET',
  });
}

export async function deactivatePost(id) {
  return request({
    url: `/api/v1/posts/${id}/`,
    method: 'DELETE',
  });
}

export async function getMyTutorProfile() {
  // UserProfileViewSet 只返回当前用户的记录
  // 这里按“list + 取第一条”的方式展示用法；你后续也可改成 retrieve。
  return request({
    url: '/api/v1/user-profiles/',
    method: 'GET',
  });
}

// 简单的“如果有就更新，没有就创建”封装
export async function upsertMyProfile(payload) {
  const list = await getMyTutorProfile();
  const rows = Array.isArray(list) ? list : list.results || [];
  if (rows.length > 0) {
    const id = rows[0].id;
    return request({
      url: `/api/v1/user-profiles/${id}/`,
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

export async function listFavorites() {
  return request({
    url: '/api/v1/favorites/',
    method: 'GET',
  });
}

export async function createFavorite(postId) {
  return request({
    url: '/api/v1/favorites/',
    method: 'POST',
    data: { post: postId },
  });
}

export async function deleteFavorite(id) {
  return request({
    url: `/api/v1/favorites/${id}/`,
    method: 'DELETE',
  });
}

export async function listMessages() {
  return request({
    url: '/api/v1/messages/',
    method: 'GET',
  });
}

export async function markMessageRead(id) {
  return request({
    url: `/api/v1/messages/${id}/`,
    method: 'PATCH',
    data: { is_read: true },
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

