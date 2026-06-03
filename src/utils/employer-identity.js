export const EMPLOYER_IDENTITY_OPTIONS = [
  { value: "parent", label: "家长", roleLabel: "家长身份", nameSuffix: "家长" },
  { value: "student", label: "学生", roleLabel: "学生身份", nameSuffix: "同学" },
];

export function getEmployerIdentityOption(value) {
  return EMPLOYER_IDENTITY_OPTIONS.find((item) => item.value === value) || null;
}

export function getEmployerRoleLabel(value, fallback = "家长/学生身份") {
  return getEmployerIdentityOption(value)?.roleLabel || fallback;
}

export function getEmployerDisplayLabel(value, fallback = "家长/学生") {
  return getEmployerIdentityOption(value)?.label || fallback;
}

export function getEmployerPostTypeLabel(value) {
  return `${getEmployerDisplayLabel(value)}找老师`;
}

export function getTeacherPostTypeLabel(value) {
  return `老师找${getEmployerDisplayLabel(value)}`;
}

export function getEmployerNameSuffix(value) {
  return getEmployerIdentityOption(value)?.nameSuffix || "";
}
