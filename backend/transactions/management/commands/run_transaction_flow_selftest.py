import json
import time
from datetime import timedelta
from decimal import Decimal

from django.conf import settings
from django.contrib.auth.hashers import make_password
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.test.utils import override_settings
from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIClient

from payments.models import PaymentOrder, RefundOrder
from posts.models import Post
from profiles.models import Resume, SchoolEmailRule, StudentEmailVerificationCode, UserProfile
from transactions.agreement_content import (
    ANTI_FRAUD_DEPOSIT_AGREEMENT_TYPE,
    ANTI_FRAUD_DEPOSIT_AGREEMENT_VERSION,
    INFO_FEE_AGREEMENT_TYPE,
    INFO_FEE_AGREEMENT_VERSION,
)
from transactions.models import AgreementConsentRecord, MatchOrder, OrderComplaint
from transactions.services import auto_complete_protection_orders, process_payment_timeout_orders
from users.auth_services import _hash_phone_code, normalize_phone, set_user_phone_binding
from users.models import PhoneVerificationCode


User = get_user_model()


class Command(BaseCommand):
    help = 'Run reusable self-test scenarios for the transaction flow without opening the mini program.'

    SCENARIO_ALL = 'all'
    SCENARIO_HAPPY_PATH = 'happy_path'
    SCENARIO_PAYMENT_TIMEOUT = 'payment_timeout'
    SCENARIO_COMPLAINT_VALID = 'complaint_valid'
    SCENARIO_COMPLAINT_INVALID = 'complaint_invalid'
    SCENARIO_COMPLAINT_BOTH_FAULT = 'complaint_both_fault'
    SCENARIO_SEED_USERS = 'seed_users'
    SCENARIO_SEED_STUDENT_EMAIL_CODE = 'seed_student_email_code'

    def add_arguments(self, parser):
        parser.add_argument(
            '--scenario',
            choices=[
                self.SCENARIO_ALL,
                self.SCENARIO_HAPPY_PATH,
                self.SCENARIO_PAYMENT_TIMEOUT,
                self.SCENARIO_COMPLAINT_VALID,
                self.SCENARIO_COMPLAINT_INVALID,
                self.SCENARIO_COMPLAINT_BOTH_FAULT,
                self.SCENARIO_SEED_USERS,
                self.SCENARIO_SEED_STUDENT_EMAIL_CODE,
            ],
            default=self.SCENARIO_ALL,
            help='Which transaction self-test scenario to run.',
        )
        parser.add_argument(
            '--tag',
            default='',
            help='Optional tag added to generated usernames/posts for easier lookup.',
        )
        parser.add_argument(
            '--login-code',
            default='666666',
            help='Pre-seeded phone login code for seed_users scenario.',
        )
        parser.add_argument(
            '--student-email',
            default='123456789@link.cuhk.edu.cn',
            help='Pre-seeded student verification email for seed_student_email_code scenario.',
        )
        parser.add_argument(
            '--student-email-code',
            default='666666',
            help='Pre-seeded student verification code for seed_student_email_code scenario.',
        )

    def handle(self, *args, **options):
        scenario = options['scenario']
        login_code = str(options['login_code']).strip() or '666666'
        student_email = str(options['student_email']).strip().lower() or '123456789@link.cuhk.edu.cn'
        student_email_code = str(options['student_email_code']).strip() or '666666'

        if scenario not in {self.SCENARIO_SEED_USERS, self.SCENARIO_SEED_STUDENT_EMAIL_CODE} and getattr(settings, 'WECHAT_PAY_MODE', '') != 'mock':
            raise CommandError('This self-test command should be run with mock payment mode, for example --settings=config.settings_test.')

        tag = options['tag'].strip() or timezone.now().strftime('%Y%m%d%H%M%S')

        runner = _SelfTestRunner(
            stdout=self.stdout,
            stderr=self.stderr,
            tag=tag,
            login_code=login_code,
            student_email=student_email,
            student_email_code=student_email_code,
        )

        with override_settings(ALLOWED_HOSTS=list(set(list(getattr(settings, 'ALLOWED_HOSTS', [])) + ['testserver', 'localhost', '127.0.0.1']))):
            if scenario == self.SCENARIO_ALL:
                scenario_names = [
                    self.SCENARIO_HAPPY_PATH,
                    self.SCENARIO_PAYMENT_TIMEOUT,
                    self.SCENARIO_COMPLAINT_VALID,
                    self.SCENARIO_COMPLAINT_INVALID,
                    self.SCENARIO_COMPLAINT_BOTH_FAULT,
                ]
            else:
                scenario_names = [scenario]

            results = []
            for name in scenario_names:
                method = getattr(runner, f'run_{name}')
                self.stdout.write(f'[selftest] running scenario={name} tag={tag}')
                results.append(method())

        self.stdout.write(self.style.SUCCESS('[selftest] all scenarios passed'))
        self.stdout.write(json.dumps(results, ensure_ascii=False, indent=2, default=str))


class _SelfTestRunner:
    def __init__(self, *, stdout, stderr, tag, login_code, student_email, student_email_code):
        self.stdout = stdout
        self.stderr = stderr
        self.tag = tag
        self.login_code = login_code
        self.student_email = student_email
        self.student_email_code = student_email_code
        self.counter = 0

    def run_seed_users(self):
        publisher = self.create_user('seed_publisher', role='employer')
        candidate = self.create_user('seed_candidate', role='teacher')
        admin = self.create_user('seed_admin', role='employer', is_staff=True)
        for user in (publisher, candidate, admin):
            self.seed_phone_login_code(user, self.login_code)
        return {
            'scenario': 'seed_users',
            'login_code': self.login_code,
            'users': [
                self.build_seed_user_result(publisher, label='publisher'),
                self.build_seed_user_result(candidate, label='candidate'),
                self.build_seed_user_result(admin, label='admin'),
            ],
        }

    def run_seed_student_email_code(self):
        rule = self.ensure_default_school_email_rule()
        record = self.seed_student_email_code(self.student_email, self.student_email_code, rule=rule)
        return {
            'scenario': 'seed_student_email_code',
            'email': self.student_email,
            'code': self.student_email_code,
            'school_code': rule.school_code,
            'school_name': rule.school_name,
            'verification_record_id': record.id,
            'expires_at': record.expires_at,
        }

    def run_happy_path(self):
        publisher = self.create_user('publisher', role='employer')
        candidate = self.create_user('candidate', role='teacher')
        post, order, publisher_client, candidate_client = self.create_selected_order(
            publisher=publisher,
            candidate=candidate,
            subject=f'selftest happy path {self.tag}',
        )
        self.confirm_viewer_continue(order=order, candidate_client=candidate_client)
        self.pay_both_deposits(
            order=order,
            publisher=publisher,
            candidate=candidate,
            publisher_client=publisher_client,
            candidate_client=candidate_client,
        )
        self.pay_info_fee(order=order, candidate=candidate, candidate_client=candidate_client)
        order.protection_deadline_at = timezone.now() - timedelta(minutes=1)
        order.save(update_fields=['protection_deadline_at', 'updated_at'])
        task_result = auto_complete_protection_orders()
        order.refresh_from_db()
        return self.build_result(
            scenario='happy_path',
            post=post,
            order=order,
            task_result=task_result,
        )

    def run_payment_timeout(self):
        publisher = self.create_user('timeout_publisher', role='employer')
        candidate = self.create_user('timeout_candidate', role='teacher')
        post, order, publisher_client, candidate_client = self.create_selected_order(
            publisher=publisher,
            candidate=candidate,
            subject=f'selftest timeout {self.tag}',
        )
        self.confirm_viewer_continue(order=order, candidate_client=candidate_client)
        self.grant_agreement_consent(
            user=publisher,
            order=order,
            agreement_type=ANTI_FRAUD_DEPOSIT_AGREEMENT_TYPE,
            version=ANTI_FRAUD_DEPOSIT_AGREEMENT_VERSION,
            scene='selftest_publisher_deposit',
        )
        publisher_resp = publisher_client.post(reverse('match-orders-pay-publisher-deposit', args=[order.id]))
        self.assert_status(publisher_resp.status_code, status.HTTP_200_OK, self.response_payload(publisher_resp))
        self.simulate_payment_success(publisher_client, publisher_resp.data)
        order.refresh_from_db()
        order.payment_deadline_at = timezone.now() - timedelta(minutes=1)
        order.save(update_fields=['payment_deadline_at', 'updated_at'])
        task_result = process_payment_timeout_orders()
        order.refresh_from_db()
        return self.build_result(
            scenario='payment_timeout',
            post=post,
            order=order,
            task_result=task_result,
        )

    def run_complaint_valid(self):
        return self._run_resolved_complaint_scenario(
            scenario='complaint_valid',
            complaint_type=OrderComplaint.ComplaintType.CONTACT_INVALID,
            reason='contact invalid and unreachable',
            evidence_urls=['https://example.com/evidence-contact-invalid.png'],
            resolution='valid',
            admin_reply='validated: effective contact not completed',
        )

    def run_complaint_invalid(self):
        return self._run_resolved_complaint_scenario(
            scenario='complaint_invalid',
            complaint_type=OrderComplaint.ComplaintType.OTHER_SERIOUS,
            reason='suspected issue but evidence is insufficient',
            evidence_urls=[],
            resolution='invalid',
            admin_reply='current evidence does not support the complaint',
        )

    def run_complaint_both_fault(self):
        return self._run_resolved_complaint_scenario(
            scenario='complaint_both_fault',
            complaint_type=OrderComplaint.ComplaintType.CONTACT_INVALID,
            reason='both sides have issues and contact was not completed',
            evidence_urls=['https://example.com/both-fault.png'],
            resolution='both_fault',
            admin_reply='both sides violated rules and contact was not completed',
        )

    def _run_resolved_complaint_scenario(self, *, scenario, complaint_type, reason, evidence_urls, resolution, admin_reply):
        publisher = self.create_user(f'{scenario}_publisher', role='employer')
        candidate = self.create_user(f'{scenario}_candidate', role='teacher')
        staff = self.create_user(f'{scenario}_staff', role='employer', is_staff=True)
        post, order, _, candidate_client = self.make_unlocked_order(
            publisher=publisher,
            candidate=candidate,
            subject=f'selftest {scenario} {self.tag}',
        )
        complaint_resp = candidate_client.post(
            reverse('order-complaints-list'),
            {
                'order': order.id,
                'target_user': publisher.id,
                'complaint_type': complaint_type,
                'reason': reason,
                'evidence_urls': evidence_urls,
            },
            format='json',
        )
        self.assert_status(complaint_resp.status_code, status.HTTP_201_CREATED, self.response_payload(complaint_resp))

        staff_client = self.api_client_for(staff)
        resolve_resp = staff_client.post(
            reverse('order-complaints-resolve', args=[complaint_resp.data['id']]),
            {
                'resolution': resolution,
                'admin_reply': admin_reply,
            },
            format='json',
        )
        self.assert_status(resolve_resp.status_code, status.HTTP_200_OK, self.response_payload(resolve_resp))
        order.refresh_from_db()
        complaint = OrderComplaint.objects.get(pk=complaint_resp.data['id'])
        return self.build_result(
            scenario=scenario,
            post=post,
            order=order,
            complaint=complaint,
        )

    def create_user(self, suffix, *, role='employer', is_staff=False):
        self.counter += 1
        idx = f'{self.tag}_{self.counter}_{suffix}'
        phone = f'139{int(time.time() * 1000 + self.counter) % 100000000:08d}'
        user = User.objects.create_user(
            username=f'selftest_{idx}',
            wechat_openid=f'selftest_wx_{idx}',
            password='pass123456',
            phone=phone,
            nickname=f'selftest_{suffix}',
            role=role,
            is_staff=is_staff,
        )
        set_user_phone_binding(user, phone)
        UserProfile.objects.create(
            user=user,
            real_name=f'selftest_{suffix}',
            location_text='Shanghai',
            employer_student_grade='grade8' if role == 'employer' else '',
            employer_target_subject='math' if role == 'employer' else '',
            employer_budget_note='150/hour' if role == 'employer' else '',
            employer_requirements='stable and responsive' if role == 'employer' else '',
            is_chsi_verified=role == 'teacher',
        )
        if role == 'teacher':
            Resume.objects.create(
                user=user,
                education='bachelor',
                school='SelfTest University',
                major='Mathematics',
                subject_tags=['math'],
                experience='three years tutoring experience',
                intro='responsible and responsive',
                chsi_verification_status='verified',
            )
        return user

    def seed_phone_login_code(self, user, code):
        phone = normalize_phone(user.phone)
        now = timezone.now()
        expires_at = now + timedelta(hours=12)
        PhoneVerificationCode.objects.filter(
            phone=phone,
            purpose=PhoneVerificationCode.Purpose.LOGIN,
            consumed_at__isnull=True,
        ).update(consumed_at=now, updated_at=now)
        return PhoneVerificationCode.objects.create(
            phone=phone,
            purpose=PhoneVerificationCode.Purpose.LOGIN,
            code_hash=_hash_phone_code(code),
            expires_at=expires_at,
            attempt_count=0,
            send_count=1,
            last_sent_at=now,
            metadata={'source': 'run_transaction_flow_selftest', 'tag': self.tag},
        )

    def ensure_default_school_email_rule(self):
        rule, _ = SchoolEmailRule.objects.update_or_create(
            school_code='cuhksz',
            defaults={
                'school_name': '香港中文大学（深圳）',
                'school_type': 'university',
                'domains': ['link.cuhk.edu.cn'],
                'local_part_regex': '^[0-9]{9}$',
                'student_id_extract_regex': '^([0-9]{9})$',
                'education_level': None,
                'example': '123456789@link.cuhk.edu.cn',
                'is_active': True,
            },
        )
        return rule

    def seed_student_email_code(self, email, code, *, rule):
        now = timezone.now()
        expires_at = now + timedelta(hours=12)
        StudentEmailVerificationCode.objects.filter(
            email=email,
            used_at__isnull=True,
        ).update(used_at=now)
        return StudentEmailVerificationCode.objects.create(
            email=email,
            code_hash=make_password(code),
            school_code=rule.school_code,
            school_name=rule.school_name,
            expires_at=expires_at,
            request_ip='127.0.0.1',
        )

    def build_seed_user_result(self, user, *, label):
        return {
            'label': label,
            'user_id': user.id,
            'role': user.role,
            'is_staff': user.is_staff,
            'phone': user.phone,
            'wechat_openid': user.wechat_openid,
            'password': 'pass123456',
        }

    def api_client_for(self, user):
        client = APIClient()
        client.force_authenticate(user=user)
        client.defaults['HTTP_HOST'] = 'testserver'
        return client

    def create_post(self, author, *, subject, unlock_fee='100.00'):
        post_type = Post.PostType.STUDENT if author.role == 'teacher' else Post.PostType.PARENT
        return Post.objects.create(
            author=author,
            post_type=post_type,
            subject=subject,
            content='Need a stable tutoring contact opportunity.',
            unlock_fee=Decimal(unlock_fee),
            review_status=Post.ReviewStatus.APPROVED,
            reviewed_at=timezone.now(),
            is_active=True,
        )

    def create_selected_order(self, *, publisher, candidate, subject):
        post = self.create_post(publisher, subject=subject)
        candidate_client = self.api_client_for(candidate)
        intent_resp = candidate_client.post(reverse('hire-intents-list'), {'post': post.id}, format='json')
        self.assert_status(intent_resp.status_code, status.HTTP_201_CREATED, self.response_payload(intent_resp))

        publisher_client = self.api_client_for(publisher)
        select_resp = publisher_client.post(reverse('hire-intents-select', args=[intent_resp.data['id']]))
        self.assert_status(select_resp.status_code, status.HTTP_201_CREATED, self.response_payload(select_resp))
        order = MatchOrder.objects.get(pk=select_resp.data['id'])
        return post, order, publisher_client, candidate_client

    def make_unlocked_order(self, *, publisher, candidate, subject):
        post, order, publisher_client, candidate_client = self.create_selected_order(
            publisher=publisher,
            candidate=candidate,
            subject=subject,
        )
        self.confirm_viewer_continue(order=order, candidate_client=candidate_client)
        self.pay_both_deposits(
            order=order,
            publisher=publisher,
            candidate=candidate,
            publisher_client=publisher_client,
            candidate_client=candidate_client,
        )
        self.pay_info_fee(order=order, candidate=candidate, candidate_client=candidate_client)
        order.refresh_from_db()
        return post, order, publisher_client, candidate_client

    def confirm_viewer_continue(self, *, order, candidate_client):
        resp = candidate_client.post(reverse('match-orders-confirm-viewer-continue', args=[order.id]))
        self.assert_status(resp.status_code, status.HTTP_200_OK, self.response_payload(resp))
        order.refresh_from_db()
        return resp

    def grant_agreement_consent(self, *, user, order, agreement_type, version, scene):
        now = timezone.now()
        return AgreementConsentRecord.objects.create(
            user=user,
            order=order,
            agreement_type=agreement_type,
            agreement_version=version,
            agreed_at=now,
            ip_address='127.0.0.1',
            user_agent='selftest',
            scene=scene,
            must_scroll_to_bottom=True,
            scrolled_to_bottom_at=now,
            checked_agreement_at=now,
        )

    def pay_both_deposits(self, *, order, publisher, candidate, publisher_client, candidate_client):
        self.grant_agreement_consent(
            user=publisher,
            order=order,
            agreement_type=ANTI_FRAUD_DEPOSIT_AGREEMENT_TYPE,
            version=ANTI_FRAUD_DEPOSIT_AGREEMENT_VERSION,
            scene='publisher_deposit_payment',
        )
        self.grant_agreement_consent(
            user=candidate,
            order=order,
            agreement_type=ANTI_FRAUD_DEPOSIT_AGREEMENT_TYPE,
            version=ANTI_FRAUD_DEPOSIT_AGREEMENT_VERSION,
            scene='candidate_deposit_payment',
        )

        publisher_resp = publisher_client.post(reverse('match-orders-pay-publisher-deposit', args=[order.id]))
        self.assert_status(publisher_resp.status_code, status.HTTP_200_OK, self.response_payload(publisher_resp))
        self.simulate_payment_success(publisher_client, publisher_resp.data)

        candidate_resp = candidate_client.post(reverse('match-orders-pay-candidate-deposit', args=[order.id]))
        self.assert_status(candidate_resp.status_code, status.HTTP_200_OK, self.response_payload(candidate_resp))
        self.simulate_payment_success(candidate_client, candidate_resp.data)
        order.refresh_from_db()
        return publisher_resp, candidate_resp

    def pay_info_fee(self, *, order, candidate, candidate_client):
        self.grant_agreement_consent(
            user=candidate,
            order=order,
            agreement_type=INFO_FEE_AGREEMENT_TYPE,
            version=INFO_FEE_AGREEMENT_VERSION,
            scene='viewer_info_fee_payment',
        )
        info_fee_resp = candidate_client.post(reverse('match-orders-pay-info-fee', args=[order.id]))
        self.assert_status(info_fee_resp.status_code, status.HTTP_200_OK, self.response_payload(info_fee_resp))
        self.simulate_payment_success(candidate_client, info_fee_resp.data)
        order.refresh_from_db()
        return info_fee_resp

    def simulate_payment_success(self, client, payload):
        notify_resp = client.post(
            reverse('payments-wechat-notify'),
            {
                'out_trade_no': payload['out_trade_no'],
                'amount': payload['amount'],
                'trade_state': 'SUCCESS',
                'transaction_id': f"mock_txn_{payload['out_trade_no']}",
            },
            format='json',
        )
        self.assert_status(notify_resp.status_code, status.HTTP_200_OK, getattr(notify_resp, 'data', notify_resp.content))
        return notify_resp

    def build_result(self, *, scenario, post, order, complaint=None, task_result=None):
        payment_rows = list(
            PaymentOrder.objects.filter(match_order=order).order_by('id').values(
                'id', 'pay_type', 'status', 'amount', 'user_id', 'out_trade_no'
            )
        )
        refund_rows = list(
            RefundOrder.objects.filter(payment_order__match_order=order).order_by('id').values(
                'id', 'payment_order_id', 'status', 'amount', 'out_refund_no'
            )
        )
        result = {
            'scenario': scenario,
            'post_id': post.id,
            'order_id': order.id,
            'intent_id': order.intent_id,
            'publisher_user_id': order.publisher_user_id,
            'candidate_user_id': order.candidate_user_id,
            'order_status': order.status,
            'payment_deadline_at': order.payment_deadline_at,
            'contact_unlocked_at': order.contact_unlocked_at,
            'protection_deadline_at': order.protection_deadline_at,
            'completed_at': order.completed_at,
            'cancelled_at': order.cancelled_at,
            'has_complaint': order.has_complaint,
            'payments': payment_rows,
            'refunds': refund_rows,
        }
        if complaint is not None:
            result['complaint'] = {
                'id': complaint.id,
                'status': complaint.status,
                'resolution': complaint.resolution,
                'appeal_status': complaint.appeal_status,
                'penalty_finalized_at': complaint.penalty_finalized_at,
            }
        if task_result is not None:
            result['task_result'] = task_result
        return result

    def assert_status(self, actual, expected, data):
        if actual != expected:
            raise CommandError(f'Expected HTTP {expected}, got {actual}. payload={data}')

    def response_payload(self, response):
        if hasattr(response, 'data'):
            return response.data
        if hasattr(response, 'content'):
            try:
                raw = response.content.decode('utf-8', errors='replace')
            except Exception:
                raw = str(response.content)
            return raw
        return str(response)
