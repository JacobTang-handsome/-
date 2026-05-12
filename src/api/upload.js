import { request } from '../utils/request';

export async function getUploadCredential(payload) {
  return request({
    url: '/api/upload/credential/',
    method: 'POST',
    data: payload,
  });
}

export async function confirmUploadedFile(payload) {
  return request({
    url: '/api/upload/confirm/',
    method: 'POST',
    data: payload,
  });
}

