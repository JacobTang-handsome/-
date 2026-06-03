import { request } from '../utils/request';

export async function getMyReferralSummary() {
  return request({
    url: '/api/referrals/me/',
    method: 'GET',
  });
}

export async function bindReferral(inviteCode, source = 'mini_program') {
  return request({
    url: '/api/referrals/bind/',
    method: 'POST',
    data: {
      invite_code: inviteCode,
      source,
    },
  });
}
