import { reactive, readonly } from 'vue';

import { listFavorites } from '../api/interactions';
import { getMe } from '../api/user';
import { clearTokens, getAccessToken, setTokens } from '../utils/token';

const state = reactive({
  initialized: false,
  isAuthenticated: false,
  me: null,
  meLoading: false,
  favoritePostIds: [],
  favoritesLoading: false,
});

let mePromise = null;
let favoritesPromise = null;

function normalizeFavoriteIds(payload) {
  const rows = Array.isArray(payload) ? payload : payload?.results || [];
  return rows.map((item) => item.post);
}

function syncAuthFlag() {
  state.isAuthenticated = !!getAccessToken();
  return state.isAuthenticated;
}

function patchMe(partial) {
  state.me = {
    ...(state.me || {}),
    ...(partial || {}),
  };
  return state.me;
}

async function refreshMe(force = false) {
  if (!syncAuthFlag()) {
    state.me = null;
    return null;
  }

  if (mePromise && !force) return mePromise;

  state.meLoading = true;
  mePromise = getMe()
    .then((me) => {
      state.me = me;
      return me;
    })
    .catch((error) => {
      state.me = null;
      syncAuthFlag();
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

async function loginWithTokens(tokens, user = null) {
  setTokens(tokens);
  syncAuthFlag();
  state.me = user;
  await Promise.allSettled([refreshMe(true), loadFavoritePostIds(true)]);
}

function logout() {
  clearTokens();
  state.isAuthenticated = false;
  state.me = null;
  state.favoritePostIds = [];
}

async function initSession() {
  if (state.initialized) return;

  syncAuthFlag();
  if (state.isAuthenticated) {
    await Promise.allSettled([refreshMe(), loadFavoritePostIds()]);
  }
  state.initialized = true;
}

export function useSessionStore() {
  return {
    state: readonly(state),
    addFavoritePostId,
    initSession,
    loadFavoritePostIds,
    loginWithTokens,
    logout,
    patchMe,
    refreshMe,
    removeFavoritePostId,
    syncAuthFlag,
  };
}
