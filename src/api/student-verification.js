import { request } from '../utils/request';

export async function getStudentVerificationStatus() {
  return request({
    url: '/api/student-verification/status/',
    method: 'GET',
  });
}

export async function sendStudentEmailCode(email) {
  return request({
    url: '/api/student-verification/send-code/',
    method: 'POST',
    data: { email },
  });
}

export async function verifyStudentEmailCode(payload) {
  return request({
    url: '/api/student-verification/verify-code/',
    method: 'POST',
    data: payload,
  });
}
