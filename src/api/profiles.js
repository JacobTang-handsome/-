import { request } from '../utils/request';
import { readWechatFileAsBase64, uploadWechatFile } from '../utils/wechat';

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

export async function uploadEducationVerificationMaterial(filePath) {
  return uploadWechatFile({
    url: '/api/v1/resumes/upload_verification_material/',
    filePath,
    name: 'file',
    cloudContainerPayload: async () => ({
      file_name: extractFileName(filePath),
      content_type: inferImageContentType(filePath),
      file_base64: await readWechatFileAsBase64(filePath),
    }),
  });
}

function extractFileName(filePath) {
  const normalizedPath = String(filePath || '').replace(/\\/g, '/');
  const segments = normalizedPath.split('/');
  return segments[segments.length - 1] || 'verification-material.jpg';
}

function inferImageContentType(filePath) {
  const lowerName = extractFileName(filePath).toLowerCase();
  if (lowerName.endsWith('.png')) return 'image/png';
  if (lowerName.endsWith('.webp')) return 'image/webp';
  return 'image/jpeg';
}

export async function getPublicProfile(userId) {
  return request({
    url: `/api/v1/public-profiles/${userId}/`,
    method: 'GET',
  });
}
