const STORAGE_KEY = "login_onboarding_state";
const EXTENDED_ONBOARDING_SEEN_KEY = "login_extended_onboarding_seen_users";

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

const EXTENDED_STEPS = new Set([
  "teacher-verification",
  "teacher-profile",
  "employer-profile",
]);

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

function readExtendedSeenUsers() {
  try {
    const stored = uni.getStorageSync(EXTENDED_ONBOARDING_SEEN_KEY);
    return Array.isArray(stored) ? stored : [];
  } catch {
    return [];
  }
}

function getExtendedOnboardingUserKey(me) {
  const userId = Number(me?.id || 0);
  return userId > 0 ? `user:${userId}` : "";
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

export function hasSeenExtendedOnboarding(me) {
  const userKey = getExtendedOnboardingUserKey(me);
  if (!userKey) return false;
  return readExtendedSeenUsers().includes(userKey);
}

export function markExtendedOnboardingSeen(me) {
  const userKey = getExtendedOnboardingUserKey(me);
  if (!userKey) return;
  const seenUsers = readExtendedSeenUsers();
  if (seenUsers.includes(userKey)) return;
  try {
    uni.setStorageSync(EXTENDED_ONBOARDING_SEEN_KEY, [...seenUsers, userKey]);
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

  const storedStep = readStorage().currentStep || "";
  if (!EXTENDED_STEPS.has(storedStep) || hasSeenExtendedOnboarding(me)) return "";

  if (me.role === "teacher") {
    if (storedStep === "teacher-profile") return "teacher-profile";
    if (storedStep === "teacher-verification") {
      return me?.student_verification?.is_verified ? "teacher-profile" : "teacher-verification";
    }
    return "";
  }

  if (me.role === "employer") {
    return storedStep === "employer-profile" ? "employer-profile" : "";
  }

  return "";
}
