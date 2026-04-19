let transitionSeed = 0;

const TRANSITION_TTL = 5000;
const transitionStore = new Map();

function cloneRect(rect = {}) {
  if (!rect) return null;
  const left = Number(rect.left);
  const top = Number(rect.top);
  const width = Number(rect.width);
  const height = Number(rect.height);

  if (![left, top, width, height].every(Number.isFinite)) {
    return null;
  }

  return {
    left,
    top,
    width,
    height,
  };
}

function normalizePayload(payload = {}) {
  const source = payload.source || {};
  const targets = payload.targets || {};

  return {
    id: payload.id,
    kind: payload.kind || "generic",
    route: payload.route || "",
    meta: payload.meta || {},
    source: {
      card: cloneRect(source.card),
      title: cloneRect(source.title),
      avatar: cloneRect(source.avatar),
      viewport: source.viewport || null,
      titleText: source.titleText || "",
      avatarText: source.avatarText || "",
      avatarUrl: source.avatarUrl || "",
      subject: source.subject || "",
    },
    targets: {
      card: cloneRect(targets.card),
      title: cloneRect(targets.title),
      avatar: cloneRect(targets.avatar),
    },
    createdAt: payload.createdAt || Date.now(),
  };
}

function cleanupTransitions() {
  const now = Date.now();
  transitionStore.forEach((value, key) => {
    if (!value || now - value.createdAt > TRANSITION_TTL) {
      transitionStore.delete(key);
    }
  });
}

export function createSharedTransitionId() {
  transitionSeed += 1;
  return `shared-${Date.now()}-${transitionSeed}`;
}

export function stageSharedTransition(payload = {}) {
  cleanupTransitions();
  const id = payload.id || createSharedTransitionId();
  const record = normalizePayload({
    ...payload,
    id,
    createdAt: Date.now(),
  });
  transitionStore.set(id, record);
  return id;
}

export function getSharedTransition(id) {
  cleanupTransitions();
  if (!id) return null;
  const record = transitionStore.get(id);
  if (!record) return null;
  return normalizePayload(record);
}

export function updateSharedTransitionTargets(id, targets = {}) {
  const record = transitionStore.get(id);
  if (!record) return null;
  const nextRecord = normalizePayload({
    ...record,
    targets: {
      ...record.targets,
      ...targets,
    },
  });
  transitionStore.set(id, nextRecord);
  return nextRecord;
}

export function clearSharedTransition(id) {
  if (!id) return;
  transitionStore.delete(id);
}

export function isSharedTransitionFresh(record, maxAge = 1500) {
  if (!record?.createdAt) return false;
  return Date.now() - record.createdAt <= maxAge;
}

export function waitForTransitionFrame(delay = 16) {
  return new Promise((resolve) => {
    setTimeout(resolve, delay);
  });
}

export function px(value) {
  const numeric = Number(value);
  return Number.isFinite(numeric) ? `${numeric}px` : "0px";
}

export function rectToStyle(rect = {}, extra = {}) {
  return {
    left: px(rect.left),
    top: px(rect.top),
    width: px(rect.width),
    height: px(rect.height),
    ...extra,
  };
}

export function buildTranslateStyle(fromRect = {}, toRect = {}, extra = {}) {
  const from = cloneRect(fromRect);
  const to = cloneRect(toRect);

  if (!from || !to) {
    return rectToStyle(to || from || {}, extra);
  }

  const translateX = from.left - to.left;
  const translateY = from.top - to.top;
  const scaleX = from.width / Math.max(to.width, 1);
  const scaleY = from.height / Math.max(to.height, 1);

  return rectToStyle(to, {
    transform: `translate(${translateX}px, ${translateY}px) scale(${scaleX}, ${scaleY})`,
    transformOrigin: "top left",
    ...extra,
  });
}

export function buildSettledStyle(rect = {}, extra = {}) {
  return rectToStyle(rect, {
    transform: "translate(0px, 0px) scale(1, 1)",
    transformOrigin: "top left",
    ...extra,
  });
}

export function measureNodes(instance, selectors = {}) {
  return new Promise((resolve) => {
    const query = uni.createSelectorQuery();
    if (instance && typeof query.in === "function") {
      try {
        query.in(instance);
      } catch (error) {
        // Fall back to the page-level query when the current runtime rejects `in(instance)`.
      }
    }
    const keys = Object.keys(selectors);

    keys.forEach((key) => {
      query.select(selectors[key]).boundingClientRect();
    });
    query.selectViewport().scrollOffset();

    query.exec((results = []) => {
      const rectMap = {};
      keys.forEach((key, index) => {
        rectMap[key] = cloneRect(results[index]);
      });
      rectMap.viewport = results[results.length - 1] || null;
      resolve(rectMap);
    });
  });
}
