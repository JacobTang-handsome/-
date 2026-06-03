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

export async function selectHireIntent(id) {
  return request({
    url: `/api/v1/hire-intents/${id}/select/`,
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

export async function getMatchOrderDetail(orderId) {
  return request({
    url: `/api/v1/match-orders/${orderId}/`,
    method: 'GET',
  });
}

export async function payPublisherDeposit(orderId) {
  return request({
    url: `/api/v1/match-orders/${orderId}/pay-publisher-deposit/`,
    method: 'POST',
  });
}

export async function confirmViewerContinue(orderId) {
  return request({
    url: `/api/v1/match-orders/${orderId}/confirm-viewer-continue/`,
    method: 'POST',
  });
}

export async function payCandidateDeposit(orderId) {
  return request({
    url: `/api/v1/match-orders/${orderId}/pay-candidate-deposit/`,
    method: 'POST',
  });
}

export async function payInfoFee(orderId, couponId = undefined) {
  return request({
    url: `/api/v1/match-orders/${orderId}/pay-info-fee/`,
    method: 'POST',
    data: couponId === undefined ? {} : { coupon_id: couponId },
  });
}

export async function getCurrentAgreement(agreementType) {
  return request({
    url: `/api/v1/agreements/${encodeURIComponent(agreementType)}/current/`,
    method: 'GET',
  });
}

export async function createAgreementConsent(payload) {
  return request({
    url: '/api/v1/agreements/consents/',
    method: 'POST',
    data: payload,
  });
}

export async function getPaymentOrder(paymentOrderId) {
  return request({
    url: `/api/v1/payments/orders/${paymentOrderId}/`,
    method: 'GET',
  });
}

export async function confirmOrderSuccess(orderId) {
  return request({
    url: `/api/v1/match-orders/${orderId}/confirm-success/`,
    method: 'POST',
  });
}

export async function confirmOrderFail(orderId) {
  return request({
    url: `/api/v1/match-orders/${orderId}/confirm-fail/`,
    method: 'POST',
  });
}

export async function reportMatchOrder(orderId, payload) {
  return request({
    url: `/api/v1/match-orders/${orderId}/report/`,
    method: 'POST',
    data: payload,
  });
}

export async function listOrderComplaints(orderId) {
  return request({
    url: `/api/v1/match-orders/${orderId}/complaints/`,
    method: 'GET',
  });
}

export async function createOrderComplaint(orderId, payload) {
  return request({
    url: `/api/v1/match-orders/${orderId}/complaints/`,
    method: 'POST',
    data: payload,
  });
}

export async function getOrderComplaintDetail(complaintId) {
  return request({
    url: `/api/v1/order-complaints/${complaintId}/`,
    method: 'GET',
  });
}

export async function respondOrderComplaint(complaintId, payload) {
  return request({
    url: `/api/v1/order-complaints/${complaintId}/respond/`,
    method: 'POST',
    data: payload,
  });
}

export async function submitOrderComplaintAppeal(complaintId, payload) {
  return request({
    url: `/api/v1/order-complaints/${complaintId}/submit-appeal/`,
    method: 'POST',
    data: payload,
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

export async function createFeedback(payload) {
  return request({
    url: '/api/v1/feedbacks/',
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

export async function submitOrderResultFeedback(orderId, payload) {
  return request({
    url: `/api/v1/match-orders/${orderId}/submit-result-feedback/`,
    method: 'POST',
    data: payload,
  });
}

export async function submitOrderTagReview(orderId, payload) {
  return request({
    url: `/api/v1/match-orders/${orderId}/submit-tag-review/`,
    method: 'POST',
    data: payload,
  });
}
