import { request } from '../utils/request';

export async function getMyReferralSummary() {
  return request({
    url: '/api/referrals/me/',
    method: 'GET',
  });
}
