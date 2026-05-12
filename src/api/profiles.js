import { request } from '../utils/request';
import { confirmUploadedFile, getUploadCredential } from './upload';
import { getWechatFileSize, uploadFileToUrl } from '../utils/wechat';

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
  const fileName = extractFileName(filePath);
  const mimeType = inferImageContentType(filePath);
  const size = await getWechatFileSize(filePath);
  const credential = await getUploadCredential({
    file_type: 'credential',
    file_name: fileName,
    mime_type: mimeType,
    size,
  });

  await uploadFileToUrl({
    uploadUrl: credential.upload_url,
    filePath,
    formData: credential.form_data || {},
    header: credential.headers || {},
  });

  const record = await confirmUploadedFile({
    file_key: credential.file_key,
    file_url: credential.file_url,
    file_type: 'credential',
    mime_type: mimeType,
    size,
  });

  return {
    url: record.file_url,
    path: record.file_key,
    file_key: record.file_key,
    file_url: record.file_url,
    file: record,
  };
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
