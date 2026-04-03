import { request } from '../utils/request';

export async function listJobPosts(params = {}) {
  // DRF router: /api/v1/job-posts/
  const qs = Object.keys(params)
    .filter((k) => params[k] !== undefined && params[k] !== null && params[k] !== '')
    .map((k) => `${encodeURIComponent(k)}=${encodeURIComponent(params[k])}`)
    .join('&');

  return request({
    url: `/api/v1/job-posts/${qs ? `?${qs}` : ''}`,
    method: 'GET',
  });
}

export async function createJobPost(payload) {
  return request({
    url: '/api/v1/job-posts/',
    method: 'POST',
    data: payload,
  });
}

export async function getMyTutorProfile() {
  // TutorProfileViewSet 只返回当前用户的记录
  // 这里按“list + 取第一条”的方式展示用法；你后续也可改成 retrieve。
  return request({
    url: '/api/v1/tutor-profiles/',
    method: 'GET',
  });
}

