export function normalizeRows(payload) {
  return Array.isArray(payload) ? payload : payload?.results || [];
}

export function formatDateTime(value) {
  if (!value) return "未知";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "未知";
  return date.toLocaleString("zh-CN");
}

export function formatMoney(value) {
  const amount = Number(value);
  return Number.isFinite(amount) ? amount.toFixed(2) : "0.00";
}

export function formatRemainingSeconds(seconds) {
  const total = Number(seconds);
  if (!Number.isFinite(total) || total <= 0) return "00:00:00";
  const safe = Math.max(Math.floor(total), 0);
  const hours = String(Math.floor(safe / 3600)).padStart(2, "0");
  const minutes = String(Math.floor((safe % 3600) / 60)).padStart(2, "0");
  const secs = String(safe % 60).padStart(2, "0");
  return `${hours}:${minutes}:${secs}`;
}

export function displayUserName(detail) {
  return detail?.nickname || detail?.phone || "匿名用户";
}

export function getCounterpartyName(order) {
  return order?.current_user_role === "publisher"
    ? displayUserName(order?.candidate_user_detail)
    : displayUserName(order?.publisher_user_detail);
}

export function getOrderPrimaryAction(order) {
  const actionMap = {
    confirm_continue: "确认继续",
    pay_publisher_deposit: "支付100元防欺诈保证金",
    pay_candidate_deposit: "支付100元防欺诈保证金",
    pay_info_fee: "支付信息服务费",
    view_contact: "查看联系方式",
    view_complaint: "查看投诉进度",
    view_wallet: "查看资金流水",
    back_to_list: "返回合作进度",
    wait_other: "等待对方处理",
  };
  return order?.primary_action_text || actionMap[order?.next_action] || "";
}

export function getOrderActionDisabled(order) {
  return order?.next_action === "wait_other";
}
