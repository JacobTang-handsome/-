import { request } from '../utils/request';

function buildQuery(params = {}) {
  const query = Object.keys(params)
    .filter((key) => params[key] !== undefined && params[key] !== null && params[key] !== '')
    .map((key) => `${encodeURIComponent(key)}=${encodeURIComponent(params[key])}`)
    .join('&');

  return query ? `?${query}` : '';
}

export async function listHireIntents(params = {}) {
  return request({
    url: `/api/v1/hire-intents/${buildQuery(params)}`,
    method: 'GET',
  });
}

export async function createHireIntent(postId) {
  return request({
    url: '/api/v1/hire-intents/',
    method: 'POST',
    data: { post: postId },
  });
}

export async function acceptHireIntent(id) {
  return request({
    url: `/api/v1/hire-intents/${id}/accept/`,
    method: 'POST',
  });
}

export async function rejectHireIntent(id) {
  return request({
    url: `/api/v1/hire-intents/${id}/reject/`,
    method: 'POST',
  });
}

export async function withdrawHireIntent(id) {
  return request({
    url: `/api/v1/hire-intents/${id}/withdraw/`,
    method: 'POST',
  });
}

export async function listMatchOrders() {
  return request({
    url: '/api/v1/match-orders/',
    method: 'GET',
  });
}

export async function payDeposit(orderId) {
  return request({
    url: `/api/v1/match-orders/${orderId}/pay_deposit/`,
    method: 'POST',
  });
}

export async function declareDeal(orderId) {
  return request({
    url: `/api/v1/match-orders/${orderId}/declare_deal/`,
    method: 'POST',
  });
}

export async function payInfoFee(orderId) {
  return request({
    url: `/api/v1/match-orders/${orderId}/pay_info_fee/`,
    method: 'POST',
  });
}

export async function declareNoDeal(orderId) {
  return request({
    url: `/api/v1/match-orders/${orderId}/declare_no_deal/`,
    method: 'POST',
  });
}

export async function requestRefund(orderId) {
  return request({
    url: `/api/v1/match-orders/${orderId}/request_refund/`,
    method: 'POST',
  });
}

export async function listReviews(params = {}) {
  return request({
    url: `/api/v1/reviews/${buildQuery(params)}`,
    method: 'GET',
  });
}

export async function createReview(payload) {
  return request({
    url: '/api/v1/reviews/',
    method: 'POST',
    data: payload,
  });
}

export async function listReports() {
  return request({
    url: '/api/v1/reports/',
    method: 'GET',
  });
}

export async function createReport(payload) {
  return request({
    url: '/api/v1/reports/',
    method: 'POST',
    data: payload,
  });
}

export async function listWalletLedgers() {
  return request({
    url: '/api/v1/wallet-ledgers/',
    method: 'GET',
  });
}
