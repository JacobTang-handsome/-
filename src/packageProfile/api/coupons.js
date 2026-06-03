import { request } from "../../utils/request";

export async function getMyCoupons() {
  return request({
    url: "/api/coupons/me/",
    method: "GET",
  });
}

export async function getCouponRecommendation(orderId) {
  return request({
    url: `/api/coupons/recommend/?order_id=${encodeURIComponent(orderId)}`,
    method: "GET",
  });
}
