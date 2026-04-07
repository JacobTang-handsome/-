import { request } from '../utils/request';

function buildQuery(params = {}) {
  const qs = Object.keys(params)
    .filter((k) => params[k] !== undefined && params[k] !== null && params[k] !== '')
    .map((k) => `${encodeURIComponent(k)}=${encodeURIComponent(params[k])}`)
    .join('&');

  return qs ? `?${qs}` : '';
}

export async function listPosts(params = {}) {
  return request({
    url: `/api/v1/posts/${buildQuery(params)}`,
    method: 'GET',
  });
}

export async function createPost(payload) {
  return request({
    url: '/api/v1/posts/',
    method: 'POST',
    data: payload,
  });
}

export async function updatePost(id, payload) {
  return request({
    url: `/api/v1/posts/${id}/`,
    method: 'PATCH',
    data: payload,
  });
}

export async function getPost(id) {
  return request({
    url: `/api/v1/posts/${id}/`,
    method: 'GET',
  });
}

export async function listMyPosts() {
  return listPosts({ mine: 1 });
}

export async function deactivatePost(id) {
  return request({
    url: `/api/v1/posts/${id}/`,
    method: 'DELETE',
  });
}

export async function togglePostActive(id) {
  return request({
    url: `/api/v1/posts/${id}/toggle_active/`,
    method: 'POST',
  });
}
