import { request } from '../utils/request';

function buildQuery(params = {}) {
  const query = Object.keys(params)
    .filter((key) => params[key] !== undefined && params[key] !== null && params[key] !== '')
    .map((key) => `${encodeURIComponent(key)}=${encodeURIComponent(params[key])}`)
    .join('&');

  return query ? `?${query}` : '';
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

export async function listMessages(params = {}) {
  return request({
    url: `/api/v1/messages/${buildQuery(params)}`,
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

export async function getMessageStats() {
  return request({
    url: '/api/v1/messages/stats/',
    method: 'GET',
  });
}
