const STORAGE_KEY = 'pending_referral_code';

function normalizeReferralCode(value) {
  let code = String(value || '').trim();
  if (!code) return '';
  if (code.startsWith('ref_')) {
    code = code.slice(4);
  }
  return code.slice(0, 24);
}

export function captureReferralCode(query = {}) {
  let scene = '';
  try {
    scene = query.scene ? decodeURIComponent(query.scene) : '';
  } catch {
    scene = query.scene || '';
  }
  const code = normalizeReferralCode(query.ref || query.referral_code || scene);
  if (code) {
    uni.setStorageSync(STORAGE_KEY, code);
  }
  return code;
}

export function getPendingReferralCode() {
  return normalizeReferralCode(uni.getStorageSync(STORAGE_KEY));
}

export function clearPendingReferralCode() {
  uni.removeStorageSync(STORAGE_KEY);
}
