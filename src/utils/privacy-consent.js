const PRIVACY_ACCEPTED = "accepted";

const PRIVACY_CONFIG = Object.freeze({
  location: {
    storageKey: "app:privacy-consent:location",
    title: "\u4f4d\u7f6e\u4fe1\u606f\u6388\u6743",
    content:
      "\u4e3a\u4e86\u5b8c\u6210 PostGIS \u4f4d\u7f6e\u5339\u914d\u3001\u5730\u56fe\u5c55\u793a\u548c\u9644\u8fd1\u4fe1\u606f\u63a8\u8350\uff0c\u6211\u4eec\u4f1a\u5728\u4f60\u540c\u610f\u540e\u6536\u96c6\u5e76\u4e0a\u4f20\u5f53\u524d\u4f4d\u7f6e\u6216\u4f60\u4e3b\u52a8\u9009\u62e9\u7684\u5730\u70b9\u3002\u82e5\u4e0d\u540c\u610f\uff0c\u5c06\u4e0d\u4f1a\u8c03\u7528\u4efb\u4f55\u4f4d\u7f6e\u76f8\u5173\u63a5\u53e3\u3002",
    deniedToast: "\u672a\u540c\u610f\u4f4d\u7f6e\u6388\u6743\uff0c\u5df2\u53d6\u6d88\u672c\u6b21\u64cd\u4f5c",
  },
  phone: {
    storageKey: "app:privacy-consent:phone",
    title: "\u624b\u673a\u53f7\u6388\u6743",
    content:
      "\u4e3a\u4e86\u53d1\u9001\u9a8c\u8bc1\u7801\uff0c\u4ee5\u53ca\u5728\u201c\u8054\u7cfb\u8001\u5e08/\u5bb6\u957f\u201d\u6d41\u7a0b\u4e2d\u6536\u96c6\u5e76\u4f7f\u7528\u624b\u673a\u53f7\u4fe1\u606f\uff0c\u6211\u4eec\u4f1a\u5728\u4f60\u540c\u610f\u540e\u518d\u8c03\u7528\u76f8\u5173\u63a5\u53e3\u3002\u82e5\u4e0d\u540c\u610f\uff0c\u5c06\u4e0d\u4f1a\u8c03\u7528\u624b\u673a\u53f7\u76f8\u5173\u63a5\u53e3\u3002",
    deniedToast: "\u672a\u540c\u610f\u624b\u673a\u53f7\u6388\u6743\uff0c\u5df2\u53d6\u6d88\u672c\u6b21\u64cd\u4f5c",
  },
});

function getPrivacyConfig(type) {
  const config = PRIVACY_CONFIG[type];
  if (!config) {
    throw new Error(`Unknown privacy consent type: ${type}`);
  }
  return config;
}

function readAcceptedStatus(storageKey) {
  try {
    return uni.getStorageSync(storageKey) === PRIVACY_ACCEPTED;
  } catch (error) {
    return false;
  }
}

function persistAcceptedStatus(storageKey) {
  try {
    uni.setStorageSync(storageKey, PRIVACY_ACCEPTED);
  } catch (error) {
    // Ignore storage failures and keep the consent flow best-effort.
  }
}

function promptPrivacyConsent(config) {
  return new Promise((resolve) => {
    uni.showModal({
      title: config.title,
      content: config.content,
      confirmText: "\u540c\u610f",
      cancelText: "\u4e0d\u540c\u610f",
      success: (res) => resolve(!!res.confirm),
      fail: () => resolve(false),
    });
  });
}

export async function ensurePrivacyConsent(type, options = {}) {
  const config = getPrivacyConfig(type);
  const { forcePrompt = false, silent = false } = options;

  if (!forcePrompt && readAcceptedStatus(config.storageKey)) {
    return true;
  }

  const granted = await promptPrivacyConsent(config);
  if (granted) {
    persistAcceptedStatus(config.storageKey);
    return true;
  }

  if (!silent && config.deniedToast) {
    uni.showToast({
      title: config.deniedToast,
      icon: "none",
      duration: 2200,
    });
  }

  return false;
}
