import { request } from "../utils/request";

export async function reportSubscribeConsent(payload) {
  return request({
    url: "/api/notifications/subscribe-consent/",
    method: "POST",
    data: payload,
  });
}

