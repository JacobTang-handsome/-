function normalizePaymentParams(payload = {}) {
  const params = payload.payment_params || payload.pay_params || payload;
  if (!params || typeof params !== "object") return null;

  const timeStamp = params.timeStamp || params.timestamp;
  const nonceStr = params.nonceStr || params.nonce_str;
  const packageValue = params.package || params.packageValue || params.package_value;
  const signType = params.signType || params.sign_type || "RSA";
  const paySign = params.paySign || params.pay_sign;

  if (!timeStamp || !nonceStr || !packageValue || !paySign) return null;

  return {
    timeStamp: String(timeStamp),
    nonceStr,
    package: packageValue,
    signType,
    paySign,
  };
}

export function requestWechatPayment(paymentParams) {
  const normalized = normalizePaymentParams(paymentParams);
  if (!normalized) {
    return Promise.reject(new Error("WeChat payment params are incomplete."));
  }

  return new Promise((resolve, reject) => {
    uni.requestPayment({
      provider: "wxpay",
      ...normalized,
      success: resolve,
      fail: reject,
    });
  });
}

export async function runPaymentAction(createPaymentOrder) {
  const payload = await createPaymentOrder();
  const paymentParams = normalizePaymentParams(payload);

  if (paymentParams) {
    await requestWechatPayment(paymentParams);
  }

  return payload;
}

function sleep(ms) {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

export async function waitForPaymentConfirmation(paymentOrderId, fetchPaymentOrder, options = {}) {
  if (!paymentOrderId || typeof fetchPaymentOrder !== "function") return null;

  const attempts = options.attempts || 3;
  const intervalMs = options.intervalMs || 1200;
  let latest = null;

  for (let index = 0; index < attempts; index += 1) {
    if (index > 0) {
      await sleep(intervalMs);
    }
    latest = await fetchPaymentOrder(paymentOrderId);
    if (latest?.status === "paid") {
      return latest;
    }
  }

  return latest;
}
