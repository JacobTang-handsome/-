import { reactive, readonly } from 'vue';

import { listFavorites } from '../api/interactions';
import { getPublicPlatformSettings, getMe } from '../api/user';
import { getHapticsEnabled, setHapticsEnabled as persistHapticsEnabled } from '../utils/haptics';
import { clearTokens, getAccessToken, setTokens } from '../utils/token';

const DEFAULT_PLATFORM_SETTINGS = Object.freeze({
  enable_phone_login: false,
  enable_wechat_login: true,
  enable_guest_mode: true,
  enable_example_mode: false,
  allow_teacher_publish_without_complete_profile: false,
  allow_employer_publish_without_complete_profile: false,
  require_post_review: true,
  demo_accounts_read_only: true,
  enable_teacher_freeze_rule: true,
  chsi_verification_mode: 'disabled',
});

const state = reactive({
  initialized: false,
  isAuthenticated: false,
  isGuest: true,
  me: null,
  role: '',
  isProfileComplete: false,
  missingProfileFields: [],
  profileCompletionContext: null,
  isTemporarilyFrozen: false,
  freezeUntil: '',
  freezeReason: '',
  teacherFailureStreak: 0,
  meLoading: false,
  favoritePostIds: [],
  favoritesLoading: false,
  hapticsEnabled: true,
  platformSettings: { ...DEFAULT_PLATFORM_SETTINGS },
  platformSettingsLoading: false,
  platformSettingsError: '',
});

let mePromise = null;
let favoritesPromise = null;
let platformSettingsPromise = null;

function normalizeFavoriteIds(payload) {
  const rows = Array.isArray(payload) ? payload : payload?.results || [];
  return rows.map((item) => item.post);
}

function mergePlatformSettings(partial = {}) {
  state.platformSettings = {
    ...DEFAULT_PLATFORM_SETTINGS,
    ...(state.platformSettings || {}),
    ...(partial || {}),
  };
  return state.platformSettings;
}

function syncAuthFlag() {
  state.isAuthenticated = !!getAccessToken();
  state.isGuest = !state.isAuthenticated;
  return state.isAuthenticated;
}

function syncDerivedStateFromMe() {
  state.role = state.me?.role || '';
  state.isProfileComplete = !!state.me?.is_profile_complete;
  state.missingProfileFields = state.me?.missing_profile_fields || [];
  state.profileCompletionContext = state.me?.profile_completion_context || null;
  state.isTemporarilyFrozen = !!state.me?.is_temporarily_frozen;
  state.freezeUntil = state.me?.freeze_until || '';
  state.freezeReason = state.me?.freeze_reason || '';
  state.teacherFailureStreak = Number(state.me?.teacher_failure_streak || 0);
  mergePlatformSettings(state.me?.platform_settings || {});
}

function patchMe(partial) {
  state.me = {
    ...(state.me || {}),
    ...(partial || {}),
  };
  syncDerivedStateFromMe();
  return state.me;
}

async function refreshPlatformSettings(force = false) {
  if (platformSettingsPromise && !force) return platformSettingsPromise;

  state.platformSettingsLoading = true;
  state.platformSettingsError = '';
  console.log('[session] refreshPlatformSettings start', {
    force,
  });
  platformSettingsPromise = getPublicPlatformSettings()
    .then((payload) => {
      console.log('[session] refreshPlatformSettings success', payload);
      state.platformSettingsError = '';
      return mergePlatformSettings(payload);
    })
    .catch((error) => {
      console.error('[session] refreshPlatformSettings fail', error);
      state.platformSettingsError = error?.message || 'Platform settings load failed';
      mergePlatformSettings();
      throw error;
    })
    .finally(() => {
      state.platformSettingsLoading = false;
      platformSettingsPromise = null;
    });

  return platformSettingsPromise;
}

async function refreshMe(force = false) {
  if (!syncAuthFlag()) {
    state.me = null;
    syncDerivedStateFromMe();
    return null;
  }

  if (mePromise && !force) return mePromise;

  state.meLoading = true;
  mePromise = getMe()
    .then((me) => {
      state.me = me;
      syncDerivedStateFromMe();
      return me;
    })
    .catch((error) => {
      state.me = null;
      syncAuthFlag();
      syncDerivedStateFromMe();
      throw error;
    })
    .finally(() => {
      state.meLoading = false;
      mePromise = null;
    });

  return mePromise;
}

async function loadFavoritePostIds(force = false) {
  if (!syncAuthFlag()) {
    state.favoritePostIds = [];
    return [];
  }

  if (favoritesPromise && !force) return favoritesPromise;

  state.favoritesLoading = true;
  favoritesPromise = listFavorites()
    .then((payload) => {
      const ids = normalizeFavoriteIds(payload);
      state.favoritePostIds = ids;
      return ids;
    })
    .catch((error) => {
      state.favoritePostIds = [];
      throw error;
    })
    .finally(() => {
      state.favoritesLoading = false;
      favoritesPromise = null;
    });

  return favoritesPromise;
}

function addFavoritePostId(postId) {
  if (!state.favoritePostIds.includes(postId)) {
    state.favoritePostIds = [...state.favoritePostIds, postId];
  }
}

function removeFavoritePostId(postId) {
  state.favoritePostIds = state.favoritePostIds.filter((id) => id !== postId);
}

function loadHapticsPreference() {
  state.hapticsEnabled = getHapticsEnabled();
  return state.hapticsEnabled;
}

function setHapticsEnabled(enabled) {
  state.hapticsEnabled = persistHapticsEnabled(enabled);
  return state.hapticsEnabled;
}

async function loginWithTokens(tokens, user = null) {
  setTokens(tokens);
  syncAuthFlag();
  state.me = user;
  syncDerivedStateFromMe();
  await Promise.allSettled([
    refreshPlatformSettings(true),
    refreshMe(true),
    loadFavoritePostIds(true),
  ]);
}

function logout() {
  clearTokens();
  state.isAuthenticated = false;
  state.isGuest = true;
  state.me = null;
  state.role = '';
  state.isProfileComplete = false;
  state.missingProfileFields = [];
  state.profileCompletionContext = null;
  state.isTemporarilyFrozen = false;
  state.freezeUntil = '';
  state.freezeReason = '';
  state.teacherFailureStreak = 0;
  state.favoritePostIds = [];
  state.hapticsEnabled = getHapticsEnabled();
}

async function initSession() {
  if (state.initialized) return;

  console.log('[session] initSession start');
  loadHapticsPreference();
  syncAuthFlag();

  await Promise.allSettled([
    refreshPlatformSettings(),
    state.isAuthenticated ? refreshMe() : Promise.resolve(null),
    state.isAuthenticated ? loadFavoritePostIds() : Promise.resolve([]),
  ]);

  state.initialized = true;
  console.log('[session] initSession completed');
}

export function useSessionStore() {
  return {
    state: readonly(state),
    addFavoritePostId,
    initSession,
    loadFavoritePostIds,
    loginWithTokens,
    logout,
    mergePlatformSettings,
    patchMe,
    refreshMe,
    refreshPlatformSettings,
    removeFavoritePostId,
    loadHapticsPreference,
    setHapticsEnabled,
    syncAuthFlag,
  };
}
