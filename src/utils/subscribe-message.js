import { reportSubscribeConsent } from "@/api/notifications";
import { SUBSCRIBE_TEMPLATE_CONFIG } from "@/config/subscribe-message";
import { requestSubscribeMessage } from "@/utils/wechat";

function resolveTemplateIds(templateKeys = []) {
  const keys = Array.isArray(templateKeys) ? templateKeys : [templateKeys];
  return keys
    .map((key) => SUBSCRIBE_TEMPLATE_CONFIG[key]?.id || "")
    .filter(Boolean)
    .slice(0, 3);
}

export async function requestSceneSubscribeMessage({ scene, templateKeys = [] }) {
  const templateIds = resolveTemplateIds(templateKeys);
  if (!scene || !templateIds.length) {
    return { requested: false, templateIds: [] };
  }

  let result = {};
  try {
    result = await requestSubscribeMessage(templateIds);
  } catch (error) {
    result = {
      _request_error: error?.message || "requestSubscribeMessage failed",
    };
  }

  try {
    await reportSubscribeConsent({
      scene,
      template_ids: templateIds,
      result,
    });
  } catch (error) {
    console.error("[subscribe-message] failed to report consent", {
      scene,
      templateIds,
      error,
    });
  }

  return {
    requested: true,
    templateIds,
    result,
  };
}

