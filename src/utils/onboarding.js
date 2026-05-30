const STORAGE_KEY = "login_onboarding_state";

const DEFAULT_STATE = {
  selectedIdentity: "",
  selectedRole: "",
  employerIdentity: "",
  surname: "",
  givenName: "",
  phone: "",
  phoneVerified: false,
  currentStep: "identity",
};

export const IDENTITY_OPTIONS = [
  { value: "employer", label: "学生/家长", role: "employer", employerIdentity: "" },
  { value: "teacher", label: "老师", role: "teacher", employerIdentity: "" },
];

export function getIdentityOption(value) {
  return IDENTITY_OPTIONS.find((item) => item.value === value) || null;
}

export function getIdentityLabel(value) {
  return getIdentityOption(value)?.label || "";
}

function readStorage() {
  try {
    return uni.getStorageSync(STORAGE_KEY) || {};
  } catch {
    return {};
  }
}

export function getOnboardingState() {
  return {
    ...DEFAULT_STATE,
    ...readStorage(),
  };
}

export function saveOnboardingState(patch = {}) {
  const next = {
    ...getOnboardingState(),
    ...patch,
  };
  try {
    uni.setStorageSync(STORAGE_KEY, next);
  } catch {}
  return next;
}

export function clearOnboardingState() {
  try {
    uni.removeStorageSync(STORAGE_KEY);
  } catch {}
}

export function buildRealName(state) {
  return [state?.surname, state?.givenName]
    .map((item) => String(item || "").trim())
    .join("");
}

export function resolveOnboardingStep(me) {
  if (!me) return "identity";
  if (!me.role || !me.real_name) return "identity";
  if (!me.phone) return "phone";
  if (!me.wechat_bound) return "wechat";
  return "";
}
