const STORAGE_PREFIX = 'match-order-read-state-v1';

function buildStorageKey(userKey) {
  return `${STORAGE_PREFIX}:${userKey || 'guest'}`;
}

function normalizeTimestamp(value) {
  const text = String(value || '').trim();
  if (!text) return '';
  const time = new Date(text).getTime();
  return Number.isFinite(time) ? new Date(time).toISOString() : '';
}

function readState(userKey) {
  if (!userKey) return {};
  try {
    const stored = uni.getStorageSync(buildStorageKey(userKey));
    return stored && typeof stored === 'object' ? stored : {};
  } catch (error) {
    return {};
  }
}

function writeState(userKey, state) {
  if (!userKey) return;
  uni.setStorageSync(buildStorageKey(userKey), state || {});
}

export function getOrderNoticeUserKey(user) {
  const userId = user?.id;
  return userId ? String(userId) : '';
}

export function getOrderNoticeVersion(order) {
  return normalizeTimestamp(order?.updated_at || order?.created_at);
}

export function isOrderUnread(order, userKey) {
  if (!userKey || !order?.id) return false;
  const currentVersion = getOrderNoticeVersion(order);
  if (!currentVersion) return false;
  const state = readState(userKey);
  return state[String(order.id)] !== currentVersion;
}

export function hasUnreadOrders(orders, userKey) {
  return (orders || []).some((order) => isOrderUnread(order, userKey));
}

export function markOrderRead(order, userKey) {
  if (!userKey || !order?.id) return;
  const currentVersion = getOrderNoticeVersion(order);
  if (!currentVersion) return;
  const state = readState(userKey);
  const orderKey = String(order.id);
  if (state[orderKey] === currentVersion) return;
  writeState(userKey, {
    ...state,
    [orderKey]: currentVersion,
  });
}
