ANTI_FRAUD_DEPOSIT_AGREEMENT_TYPE = "anti_fraud_deposit_agreement"
INFO_FEE_AGREEMENT_TYPE = "info_fee_agreement"

ANTI_FRAUD_DEPOSIT_AGREEMENT_VERSION = "V1.1"
INFO_FEE_AGREEMENT_VERSION = "V1.1"
COMPLAINT_RULES_VERSION = "V1.1"


ANTI_FRAUD_DEPOSIT_AGREEMENT_TITLE = "防欺诈保证金及有效联系保障协议"
INFO_FEE_AGREEMENT_TITLE = "信息服务费及有效联系保障协议"
COMPLAINT_RULES_TITLE = "投诉处理、申诉、账号限制及安全提示规则"


ANTI_FRAUD_DEPOSIT_AGREEMENT_BODY = """\
1. 防欺诈保证金金额：100元/人，不是定金、课时费、信息服务费或佣金。
2. 平台服务边界：仅保障信息撮合和有效联系机会，不承诺成交或后续履约。
3. 付款顺序：双方先支付防欺诈保证金，再由浏览者支付29.9元信息服务费，之后才释放联系方式。
4. 72小时保障：联系方式释放后进入72小时有效联系保障期；无投诉则双方保证金原路退回。
5. 投诉处理：保障期内投诉将冻结双方保证金及信息服务费，进入审核流程。
6. 明确违规：虚假联系方式、失联、严重虚假、诱导私下转账、骚扰威胁、付款前绕过平台交换联系方式等。
7. 强规则：付款前绕过平台交换联系方式，首次成立即可扣违规方防欺诈保证金并限制账号。
8. 双方违规：平台可依据过错程度处理双方保证金。
"""


INFO_FEE_AGREEMENT_BODY = """\
1. 信息服务费金额：29.9元/次，由浏览者支付。
2. 费用性质：购买有效联系方式和基本可沟通机会，不保证成交、试课满意或长期合作。
3. 有效联系标准：联系方式真实有效、身份基本一致、72小时内有基本回应、无严重虚假或严重违规。
4. 可退条件：仅在平台认定“有效联系未完成”时，信息服务费可退。
5. 不退情形：价格未谈拢、时间地点不合适、试课不满意、未长期合作等普通协商失败。
6. 投诉期：联系方式释放后72小时内可投诉；投诉后冻结相关资金并按规则审核。
7. 投诉成立但已完成有效联系：信息服务费不退，保证金另按违规责任处理。
"""


COMPLAINT_RULES_BODY = """\
1. 投诉范围（9类）：联系方式无效、非本人、72小时完全不回复、身份严重虚假、需求/服务严重虚假、诱导私下转账、骚扰威胁、付款前交换联系方式、其他严重违规。
2. 证据要求：前8类至少1项证据；第9类可先文字说明，平台可要求补证。
3. 处理时限：被投诉方24小时回应；平台原则上48小时审核，复杂情形可延长一次最长72小时。
4. 资金冻结：投诉提交后冻结双方保证金与信息服务费，直至结论或申诉处理完成。
5. 申诉规则：结果通知后24小时内可申诉一次，须提交新证据或新说明。
6. 账号限制：警告、限制联系、限制发布、降曝光、暂停、封禁，按情节分级处理。
"""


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
