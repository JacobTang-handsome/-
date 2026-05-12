import { API_BASE_URL } from "../config";
import { callCloudContainer, canUseCloudContainer } from "./cloud-container";
import { getAccessToken } from "./token";

function invokeUniApi(name, options = {}) {
  return new Promise((resolve, reject) => {
    const api = uni?.[name];
    if (typeof api !== "function") {
      reject(new Error(`${name} is not available in this runtime.`));
      return;
    }

    api({
      ...options,
      success: resolve,
      fail: reject,
    });
  });
}

export function requestWeChatLoginCode() {
  return invokeUniApi("login", { provider: "weixin" }).then((res) => {
    if (!res?.code) {
      throw new Error("WeChat login code is empty.");
    }
    return res.code;
  });
}

export function getPhoneCodeFromEvent(event) {
  return event?.detail?.code || "";
}

export function requestSubscribeMessage(tmplIds = []) {
  const ids = Array.isArray(tmplIds) ? tmplIds.filter(Boolean) : [tmplIds].filter(Boolean);
  if (!ids.length) return Promise.resolve({});

  return invokeUniApi("requestSubscribeMessage", { tmplIds: ids });
}

export function chooseWechatMedia(options = {}) {
  const {
    count = 1,
    mediaType = ["image"],
    sourceType = ["album", "camera"],
    sizeType = ["compressed"],
    maxDuration = 30,
    camera = "back",
  } = options;

  if (typeof uni.chooseMedia === "function") {
    return invokeUniApi("chooseMedia", {
      count,
      mediaType,
      sourceType,
      maxDuration,
      camera,
    }).then((res) => res.tempFiles || []);
  }

  return invokeUniApi("chooseImage", {
    count,
    sizeType,
    sourceType,
  }).then((res) => (res.tempFilePaths || []).map((tempFilePath) => ({ tempFilePath })));
}

export async function chooseSingleImage(options = {}) {
  const files = await chooseWechatMedia({
    ...options,
    count: 1,
    mediaType: ["image"],
  });
  return files[0]?.tempFilePath || files[0]?.path || "";
}

export async function uploadWechatFile({
  url,
  filePath,
  name = "file",
  formData = {},
  header = {},
  cloudContainerPayload,
}) {
  const access = getAccessToken();

  if (canUseCloudContainer() && cloudContainerPayload) {
    const data = typeof cloudContainerPayload === "function"
      ? await cloudContainerPayload()
      : cloudContainerPayload;

    const response = await callCloudContainer({
      path: url,
      method: "POST",
      header: {
        ...(access ? { Authorization: `Bearer ${access}` } : {}),
        "content-type": "application/json",
        ...header,
      },
      data,
    });

    if (response.statusCode < 200 || response.statusCode >= 300) {
      throw new Error(`Upload failed: ${response.statusCode}`);
    }

    return response.data;
  }

  return new Promise((resolve, reject) => {
    uni.uploadFile({
      url: url.startsWith("http") ? url : `${API_BASE_URL}${url}`,
      filePath,
      name,
      formData,
      header: {
        ...(access ? { Authorization: `Bearer ${access}` } : {}),
        ...header,
      },
      success: (res) => {
        if (res.statusCode < 200 || res.statusCode >= 300) {
          reject(new Error(`Upload failed: ${res.statusCode}`));
          return;
        }
        try {
          resolve(typeof res.data === "string" ? JSON.parse(res.data || "{}") : res.data);
        } catch (error) {
          reject(error);
        }
      },
      fail: reject,
    });
  });
}

export function uploadFileToUrl({
  uploadUrl,
  filePath,
  name = "file",
  formData = {},
  header = {},
}) {
  return new Promise((resolve, reject) => {
    uni.uploadFile({
      url: uploadUrl,
      filePath,
      name,
      formData,
      header,
      success: (res) => {
        if (res.statusCode < 200 || res.statusCode >= 300) {
          reject(new Error(`Upload failed: ${res.statusCode}`));
          return;
        }
        resolve(res);
      },
      fail: reject,
    });
  });
}

export function getWechatFileSize(filePath) {
  return new Promise((resolve) => {
    if (typeof wx === "undefined" || typeof wx.getFileSystemManager !== "function") {
      resolve(1);
      return;
    }

    wx.getFileSystemManager().stat({
      path: filePath,
      success: (res) => resolve(res?.stats?.size || 1),
      fail: () => resolve(1),
    });
  });
}

export function readWechatFileAsBase64(filePath) {
  return new Promise((resolve, reject) => {
    if (typeof wx === "undefined" || typeof wx.getFileSystemManager !== "function") {
      reject(new Error("Current runtime does not support wx.getFileSystemManager."));
      return;
    }

    wx.getFileSystemManager().readFile({
      filePath,
      encoding: "base64",
      success: (res) => resolve(res.data),
      fail: reject,
    });
  });
}

export function openCustomerServiceChat(options = {}) {
  if (typeof wx !== "undefined" && typeof wx.openCustomerServiceChat === "function") {
    return new Promise((resolve, reject) => {
      wx.openCustomerServiceChat({
        ...options,
        success: resolve,
        fail: reject,
      });
    });
  }

  return Promise.reject(new Error("Customer service chat is not available in this runtime."));
}
