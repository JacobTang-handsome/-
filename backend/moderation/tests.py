from unittest.mock import patch

import django
from django.test import SimpleTestCase

django.setup()

from .services import moderate_text, moderate_text_fields, normalize_text


class ModerationRuleTests(SimpleTestCase):
    def setUp(self):
        self.whitelist_patch = patch("moderation.services._is_whitelisted", return_value=False)
        self.whitelist_patch.start()

    def tearDown(self):
        self.whitelist_patch.stop()

    def assert_blocked(self, text, tag):
        decision = moderate_text(text, content_type="message", strict=True)
        self.assertEqual(decision.result, "block", text)
        self.assertIn(tag, decision.risk_tags)

    def assert_reviewed(self, text, tag):
        decision = moderate_text(text, content_type="post", strict=True)
        self.assertEqual(decision.result, "review", text)
        self.assertIn(tag, decision.risk_tags)

    def assert_passed(self, text):
        decision = moderate_text(text, content_type="post", strict=True)
        self.assertEqual(decision.result, "pass", text)

    def test_phone_variants_are_blocked(self):
        samples = [
            "13800138000",
            "138 0013 8000",
            "138-0013-8000",
            "1 3 8 0 0 1 3 8 0 0 0",
            "\u4e00\u4e09\u516b\u96f6\u96f6\u4e00\u4e09\u516b\u96f6\u96f6\u96f6",
            "\u5e7a\u4e09\u516b\u96f6\u96f6\u4e00\u4e09\u516b\u96f6\u96f6\u96f6",
            "\u58f9\u53c1\u634c\u96f6\u96f6\u58f9\u53c1\u634c\u96f6\u96f6\u96f6",
        ]
        for sample in samples:
            self.assert_blocked(sample, "phone")

    def test_chinese_number_normalization(self):
        self.assertIn("13800138000", normalize_text("\u5e7a\u4e09\u516b-\u96f6\u96f6\u4e00\u4e09-\u516b\u96f6\u96f6\u96f6"))

    def test_wechat_variants_are_blocked(self):
        samples = [
            "\u52a0\u6211\u5fae\u4fe1 abc123",
            "vx abc123",
            "wx: abc123",
            "v\uff1aa b c 1 2 3",
            "\u5fae\u6211",
            "\u52a0\u6211\u8587",
        ]
        for sample in samples:
            self.assert_blocked(sample, "wechat")
        for sample in ["\u770b\u6211\u6635\u79f0\u52a0", "\u4e3b\u9875\u6709\u8054\u7cfb\u65b9\u5f0f"]:
            decision = moderate_text(sample, content_type="post", strict=True)
            self.assertIn(decision.result, {"review", "block"})
            self.assertTrue({"contact_hint", "wechat"} & decision.risk_tags)

    def test_qq_variants_are_blocked(self):
        for sample in ["QQ12345678", "q 12345678", "\u6263\u6263 12345678", "\u52a0\u4f01\u9e45 12345678"]:
            self.assert_blocked(sample, "qq")

    def test_email_is_blocked(self):
        for sample in ["test@qq.com", "abc@gmail.com", "user@school.edu"]:
            self.assert_blocked(sample, "email")

    def test_links_are_blocked(self):
        for sample in ["https://example.com", "www.example.com", "t.cn/abc", "bit.ly/abc"]:
            self.assert_blocked(sample, "url")

    def test_external_platform_contact_is_blocked(self):
        samples = [
            "\u5c0f\u7ea2\u4e66\u641c\u6211 abc",
            "\u6296\u97f3\u53f7 abc123",
            "\u95f2\u9c7c\u62cd",
            "B\u7ad9\u79c1\u4fe1\u6211",
            "telegram \u8054\u7cfb",
            "tg: abc123",
        ]
        for sample in samples:
            self.assert_blocked(sample, "external_platform")

    def test_short_aliases_do_not_match_inside_normal_words_or_field_names(self):
        decision = moderate_text_fields(
            {
                "employer_target_subject": "\u6570\u5b66",
                "employer_budget_note": "150-200\u5143\u6bcf\u5c0f\u65f6",
                "employer_requirements": "\u5e0c\u671b\u8001\u5e08\u8010\u5fc3",
            },
            content_type="profile",
            strict=True,
        )
        self.assertEqual(decision.result, "pass")

    def test_resume_normal_content_passes(self):
        decision = moderate_text_fields(
            {
                "school": "\u6df1\u5733\u5927\u5b66",
                "major": "\u8ba1\u7b97\u673a",
                "intro": "\u4eca\u5929\u8bb2 Python \u57fa\u7840",
            },
            content_type="resume",
            strict=True,
        )
        self.assertEqual(decision.result, "pass")

    def test_offline_deal_hints_are_reviewed_or_blocked(self):
        reviewed = ["\u79c1\u4e0b\u804a", "\u7ebf\u4e0b\u804a", "\u5e73\u53f0\u4e0d\u65b9\u4fbf\u8bf4", "\u52a0\u4e86\u518d\u8bf4", "\u770b\u5934\u50cf", "\u8bfe\u65f6\u8d39\u79c1\u4e0b\u8c08"]
        blocked = ["\u4e0d\u8d70\u5e73\u53f0", "\u76f4\u63a5\u8f6c\u6211", "\u5fae\u4fe1\u4ed8\u6b3e"]
        for sample in reviewed:
            self.assert_reviewed(sample, "contact_hint")
        for sample in blocked:
            decision = moderate_text(sample, content_type="message", strict=True)
            self.assertEqual(decision.result, "block", sample)
        decision = moderate_text("\u8054\u7cfb\u65b9\u5f0f\u5728\u56fe\u91cc", content_type="message", strict=True)
        self.assertIn(decision.result, {"review", "block"})

    def test_normal_content_is_not_overblocked(self):
        samples = [
            "\u6211\u60f3\u627e\u4e00\u4e2a\u6570\u5b66\u8001\u5e08",
            "\u5fae\u4fe1\u5c0f\u7a0b\u5e8f\u6253\u4e0d\u5f00\u600e\u4e48\u529e",
            "\u6211\u662f\u8ba1\u7b97\u673a\u4e13\u4e1a\u5b66\u751f",
            "\u8bfe\u7a0b\u65f6\u95f4\u662f 13:00-15:00",
            "\u9884\u7b97\u662f 150-200 \u5143\u6bcf\u5c0f\u65f6",
            "\u5b66\u6821\u90ae\u7bb1\u7528\u4e8e\u8ba4\u8bc1",
            "\u4eca\u5929\u8bb2 Python \u57fa\u7840",
            "\u6211\u7684\u8bfe\u7a0b\u9002\u5408\u521d\u4e2d\u751f",
            "QQ \u97f3\u4e50\u6253\u4e0d\u5f00",
            "\u8fd9\u9053\u9898\u7b54\u6848\u662f 123456\uff0c\u4f46\u6ca1\u6709\u8054\u7cfb\u65b9\u5f0f\u4e0a\u4e0b\u6587",
        ]
        for sample in samples:
            self.assert_passed(sample)
