import { captureReferralCode } from "./referral";

export function captureReferralFromLaunchOptions(options = {}) {
  return captureReferralCode(options.query || {});
}

export function buildReferralPath(path = "/pages/login/index", referralCode = "") {
  if (!referralCode) return path;
  const separator = path.includes("?") ? "&" : "?";
  return `${path}${separator}referral_code=${encodeURIComponent(referralCode)}`;
}

export function createReferralShareMessage({
  title = "来看看这个家教匹配小程序",
  path = "/pages/login/index",
  referralCode = "",
  imageUrl = "",
} = {}) {
  return {
    title,
    path: buildReferralPath(path, referralCode),
    ...(imageUrl ? { imageUrl } : {}),
  };
}
