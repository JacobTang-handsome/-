from functools import lru_cache
from pathlib import Path


ANTI_FRAUD_DEPOSIT_AGREEMENT_TYPE = "anti_fraud_deposit_agreement"
INFO_FEE_AGREEMENT_TYPE = "info_fee_agreement"

AGREEMENTS_DIR = Path(__file__).resolve().parents[1] / "docs" / "agreements"


def _normalize_lines(path):
    return [line.strip() for line in path.read_text(encoding="utf-8").replace("\ufeff", "").splitlines()]


def _extract_version(lines):
    for index, line in enumerate(lines):
        if not line.startswith("版本号"):
            continue
        version = line.split("：", 1)[1].strip()
        next_index = index + 1
        while next_index < len(lines):
            candidate = lines[next_index]
            if not candidate:
                next_index += 1
                continue
            if "：" in candidate or candidate.startswith("一、"):
                break
            version += candidate
            next_index += 1
        return version or "V1.0"
    return "V1.0"


@lru_cache(maxsize=None)
def _load_agreement_document(filename):
    lines = [line for line in _normalize_lines(AGREEMENTS_DIR / filename) if line]
    if not lines:
        raise ValueError(f"Agreement document is empty: {filename}")

    title = lines[0]
    version = _extract_version(lines)
    body_start = 1
    for index, line in enumerate(lines):
        if line.startswith("适用场景") or line.startswith("一、"):
            body_start = index
            break

    return {
        "title": title,
        "version": version,
        "body": "\n".join(lines[body_start:]).strip(),
    }


ANTI_FRAUD_DEPOSIT_AGREEMENT_VERSION = _load_agreement_document("agreement_deposit.txt")["version"]
INFO_FEE_AGREEMENT_VERSION = _load_agreement_document("agreement_info_fee.txt")["version"]
COMPLAINT_RULES_VERSION = _load_agreement_document("agreement_complaint_rules.txt")["version"]

ANTI_FRAUD_DEPOSIT_AGREEMENT_TITLE = _load_agreement_document("agreement_deposit.txt")["title"]
INFO_FEE_AGREEMENT_TITLE = _load_agreement_document("agreement_info_fee.txt")["title"]
COMPLAINT_RULES_TITLE = _load_agreement_document("agreement_complaint_rules.txt")["title"]

ANTI_FRAUD_DEPOSIT_AGREEMENT_BODY = _load_agreement_document("agreement_deposit.txt")["body"]
INFO_FEE_AGREEMENT_BODY = _load_agreement_document("agreement_info_fee.txt")["body"]
COMPLAINT_RULES_BODY = _load_agreement_document("agreement_complaint_rules.txt")["body"]


def get_agreement_payload(agreement_type):
    if agreement_type == ANTI_FRAUD_DEPOSIT_AGREEMENT_TYPE:
        return {
            "agreement_type": agreement_type,
            "title": ANTI_FRAUD_DEPOSIT_AGREEMENT_TITLE,
            "version": ANTI_FRAUD_DEPOSIT_AGREEMENT_VERSION,
            "body": ANTI_FRAUD_DEPOSIT_AGREEMENT_BODY,
        }
    if agreement_type == INFO_FEE_AGREEMENT_TYPE:
        return {
            "agreement_type": agreement_type,
            "title": INFO_FEE_AGREEMENT_TITLE,
            "version": INFO_FEE_AGREEMENT_VERSION,
            "body": INFO_FEE_AGREEMENT_BODY,
        }
    raise ValueError("Unsupported agreement_type.")
