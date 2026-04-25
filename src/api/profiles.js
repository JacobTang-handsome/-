import { request } from '../utils/request';
import { API_BASE_URL } from '../config';
import { callCloudContainer, canUseCloudContainer } from '../utils/cloud-container';
import { getAccessToken } from '../utils/token';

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
  const access = getAccessToken();

  if (canUseCloudContainer()) {
    const response = await callCloudContainer({
      path: '/api/v1/resumes/upload_verification_material/',
      method: 'POST',
      header: {
        ...(access ? { Authorization: `Bearer ${access}` } : {}),
        'content-type': 'application/json',
      },
      data: {
        file_name: extractFileName(filePath),
        content_type: inferImageContentType(filePath),
        file_base64: await readFileAsBase64(filePath),
      },
    });

    if (response.statusCode < 200 || response.statusCode >= 300) {
      throw new Error(`Upload failed: ${response.statusCode}`);
    }

    return response.data;
  }

  return new Promise((resolve, reject) => {
    uni.uploadFile({
      url: `${API_BASE_URL}/api/v1/resumes/upload_verification_material/`,
      filePath,
      name: 'file',
      header: access ? { Authorization: `Bearer ${access}` } : {},
      success: (res) => {
        if (res.statusCode < 200 || res.statusCode >= 300) {
          reject(new Error(`上传失败：${res.statusCode}`));
          return;
        }
        try {
          resolve(JSON.parse(res.data || '{}'));
        } catch (error) {
          reject(error);
        }
      },
      fail: reject,
    });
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

function readFileAsBase64(filePath) {
  return new Promise((resolve, reject) => {
    if (typeof wx === 'undefined' || typeof wx.getFileSystemManager !== 'function') {
      reject(new Error('Current runtime does not support wx.getFileSystemManager.'));
      return;
    }

    wx.getFileSystemManager().readFile({
      filePath,
      encoding: 'base64',
      success: (res) => resolve(res.data),
      fail: reject,
    });
  });
}

export async function getPublicProfile(userId) {
  return request({
    url: `/api/v1/public-profiles/${userId}/`,
    method: 'GET',
  });
}
