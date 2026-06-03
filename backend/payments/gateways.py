import base64
import json
import logging
import secrets
import sys
import time
from decimal import Decimal

import requests
from django.conf import settings
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.serialization import load_pem_public_key


WECHAT_PAY_API_BASE = 'https://api.mch.weixin.qq.com'
logger = logging.getLogger(__name__)


class WechatPayGateway:
    def create_jsapi_prepay(self, *, payment_order, openid):
        self._validate_common_settings()
        if not openid:
            raise ValueError('WeChat openid is required for JSAPI payment.')
        body = {
            'appid': settings.WECHAT_MINI_APPID,
            'mchid': settings.WECHAT_PAY_MCH_ID,
            'description': self._description_for_payment(payment_order),
            'out_trade_no': payment_order.out_trade_no,
            'notify_url': settings.WECHAT_PAY_NOTIFY_URL,
            'amount': {'total': _yuan_to_fen(payment_order.amount), 'currency': 'CNY'},
            'payer': {'openid': openid},
        }
        response = self._request('POST', '/v3/pay/transactions/jsapi', body)
        prepay_id = response['prepay_id']
        return self._build_jsapi_payment_params(prepay_id=prepay_id)

    def parse_payment_notify(self, *, body, headers):
        payload = self._parse_notify_payload(body=body, headers=headers)
        amount = payload.get('amount') or {}
        return {
            'out_trade_no': payload.get('out_trade_no', ''),
            'transaction_id': payload.get('transaction_id', ''),
            'amount': _fen_to_yuan(amount.get('payer_total', amount.get('total', 0))),
            'success': payload.get('trade_state') == 'SUCCESS',
            'raw': payload,
        }

    def create_refund(self, *, refund_order):
        self._validate_common_settings()
        payment_order = refund_order.payment_order
        body = {
            'out_trade_no': payment_order.out_trade_no,
            'out_refund_no': refund_order.out_refund_no,
            'reason': 'deposit_refund',
            'notify_url': settings.WECHAT_PAY_REFUND_NOTIFY_URL,
            'amount': {
                'refund': _yuan_to_fen(refund_order.amount),
                'total': _yuan_to_fen(payment_order.amount),
                'currency': 'CNY',
            },
        }
        response = self._request('POST', '/v3/refund/domestic/refunds', body)
        return {
            'out_refund_no': refund_order.out_refund_no,
            'refund_id': response.get('refund_id', ''),
            'status': response.get('status', ''),
            'raw': response,
        }

    def query_refund(self, *, out_refund_no):
        self._validate_common_settings()
        response = self._request('GET', f'/v3/refund/domestic/refunds/{out_refund_no}')
        amount = response.get('amount') or {}
        return {
            'out_refund_no': response.get('out_refund_no', out_refund_no),
            'refund_id': response.get('refund_id', ''),
            'amount': _fen_to_yuan(amount.get('refund', 0)),
            'success': response.get('status') == 'SUCCESS',
            'status': response.get('status', ''),
            'raw': response,
        }

    def parse_refund_notify(self, *, body, headers):
        payload = self._parse_notify_payload(body=body, headers=headers)
        amount = payload.get('amount') or {}
        return {
            'out_trade_no': payload.get('out_trade_no', ''),
            'out_refund_no': payload.get('out_refund_no', ''),
            'refund_id': payload.get('refund_id', ''),
            'amount': _fen_to_yuan(amount.get('refund', 0)),
            'success': payload.get('refund_status') == 'SUCCESS',
            'raw': payload,
        }

    def _request(self, method, path, body=None):
        method = str(method or 'GET').upper()
        body_text = ''
        if body is not None and method in {'POST', 'PUT', 'PATCH'}:
            body_text = json.dumps(body, ensure_ascii=False, separators=(',', ':'))
        headers = {
            'Authorization': self._authorization_header(method=method, path=path, body=body_text),
            'Accept': 'application/json',
            'Content-Type': 'application/json',
        }
        payload = body_text.encode('utf-8') if body_text else None
        response = requests.request(
            method,
            f'{WECHAT_PAY_API_BASE}{path}',
            data=payload,
            headers=headers,
            timeout=settings.WECHAT_API_TIMEOUT_SECONDS,
        )
        if response.status_code >= 400:
            logger.warning(
                'WeChat Pay API error path=%s status=%s body=%s response=%s',
                path,
                response.status_code,
                body_text,
                response.text,
            )
            raise ValueError(f'WeChat Pay API error {response.status_code}: {response.text}')
        return response.json()

    def _authorization_header(self, *, method, path, body):
        timestamp = str(int(time.time()))
        nonce = secrets.token_hex(16)
        message = f'{method}\n{path}\n{timestamp}\n{nonce}\n{body}\n'
        signature = self._sign(message)
        return (
            'WECHATPAY2-SHA256-RSA2048 '
            f'mchid="{settings.WECHAT_PAY_MCH_ID}",'
            f'nonce_str="{nonce}",'
            f'timestamp="{timestamp}",'
            f'serial_no="{settings.WECHAT_PAY_SERIAL_NO}",'
            f'signature="{signature}"'
        )

    def _build_jsapi_payment_params(self, *, prepay_id):
        timestamp = str(int(time.time()))
        nonce = secrets.token_hex(16)
        package_value = f'prepay_id={prepay_id}'
        message = f'{settings.WECHAT_MINI_APPID}\n{timestamp}\n{nonce}\n{package_value}\n'
        return {
            'timeStamp': timestamp,
            'nonceStr': nonce,
            'package': package_value,
            'signType': 'RSA',
            'paySign': self._sign(message),
        }

    def _parse_notify_payload(self, *, body, headers):
        body_text = body.decode('utf-8') if isinstance(body, bytes) else str(body or '')
        self._verify_notify_signature(body_text=body_text, headers=headers)
        outer = json.loads(body_text)
        resource = outer.get('resource') or {}
        decrypted = self._decrypt_resource(resource)
        return json.loads(decrypted)

    def _verify_notify_signature(self, *, body_text, headers):
        timestamp = _header(headers, 'Wechatpay-Timestamp')
        nonce = _header(headers, 'Wechatpay-Nonce')
        signature = _header(headers, 'Wechatpay-Signature')
        serial = _header(headers, 'Wechatpay-Serial')
        if not timestamp or not nonce or not signature or not serial:
            raise ValueError('Missing WeChat Pay notification signature headers.')
        public_key = self._wechat_pay_public_key(serial)
        message = f'{timestamp}\n{nonce}\n{body_text}\n'.encode('utf-8')
        public_key.verify(
            base64.b64decode(signature),
            message,
            padding.PKCS1v15(),
            hashes.SHA256(),
        )

    def _decrypt_resource(self, resource):
        api_key = getattr(settings, 'WECHAT_PAY_API_V3_KEY', '')
        if not api_key:
            raise ValueError('WECHAT_PAY_API_V3_KEY is required to decrypt WeChat Pay notifications.')
        aesgcm = AESGCM(api_key.encode('utf-8'))
        associated_data = (resource.get('associated_data') or '').encode('utf-8')
        nonce = (resource.get('nonce') or '').encode('utf-8')
        ciphertext = base64.b64decode(resource.get('ciphertext') or '')
        return aesgcm.decrypt(nonce, ciphertext, associated_data).decode('utf-8')

    def _sign(self, message):
        private_key = serialization.load_pem_private_key(_read_bytes(settings.WECHAT_PAY_PRIVATE_KEY_PATH), password=None)
        signature = private_key.sign(message.encode('utf-8'), padding.PKCS1v15(), hashes.SHA256())
        return base64.b64encode(signature).decode('utf-8')

    def _validate_common_settings(self):
        required = {
            'WECHAT_MINI_APPID': settings.WECHAT_MINI_APPID,
            'WECHAT_PAY_MCH_ID': settings.WECHAT_PAY_MCH_ID,
            'WECHAT_PAY_SERIAL_NO': settings.WECHAT_PAY_SERIAL_NO,
            'WECHAT_PAY_PRIVATE_KEY_PATH': settings.WECHAT_PAY_PRIVATE_KEY_PATH,
        }
        missing = [name for name, value in required.items() if not value]
        if missing:
            raise ValueError(f'Missing WeChat Pay settings: {", ".join(missing)}')

    def _wechat_pay_public_key(self, serial):
        public_key_id = getattr(settings, 'WECHAT_PAY_PUBLIC_KEY_ID', '')
        public_key_path = getattr(settings, 'WECHAT_PAY_PUBLIC_KEY_PATH', '')
        if public_key_id and public_key_path:
            if serial != public_key_id:
                raise ValueError('WeChat Pay notification public key id does not match Wechatpay-Serial.')
            return load_pem_public_key(_read_bytes(public_key_path))

        cert_path = getattr(settings, 'WECHAT_PAY_PLATFORM_CERT_PATH', '')
        if not cert_path:
            raise ValueError(
                'Either WECHAT_PAY_PLATFORM_CERT_PATH or '
                'WECHAT_PAY_PUBLIC_KEY_ID + WECHAT_PAY_PUBLIC_KEY_PATH is required '
                'to verify WeChat Pay notifications.'
            )
        certificate = x509.load_pem_x509_certificate(_read_bytes(cert_path))
        return certificate.public_key()

    def _description_for_payment(self, payment_order):
        if payment_order.pay_type == 'publisher_deposit':
            return 'Publisher deposit'
        if payment_order.pay_type == 'candidate_deposit':
            return 'Candidate deposit'
        return 'Information service fee'


class MockWechatPayGateway:
    def create_jsapi_prepay(self, *, payment_order, openid):
        nonce = secrets.token_hex(8)
        package_value = f'prepay_id=mock_{payment_order.out_trade_no}'
        return {
            'timeStamp': str(int(time.time())),
            'nonceStr': nonce,
            'package': package_value,
            'signType': 'RSA',
            'paySign': base64.b64encode(f'{payment_order.out_trade_no}:{nonce}'.encode()).decode(),
        }

    def parse_payment_notify(self, *, body, headers):
        payload = _json_body(body)
        return {
            'out_trade_no': payload.get('out_trade_no', ''),
            'transaction_id': payload.get('transaction_id') or f"mock_txn_{payload.get('out_trade_no', '')}",
            'amount': Decimal(str(payload.get('amount', '0'))),
            'success': payload.get('trade_state', 'SUCCESS') == 'SUCCESS',
            'raw': payload,
        }

    def create_refund(self, *, refund_order):
        return {
            'out_refund_no': refund_order.out_refund_no,
            'refund_id': f'mock_refund_{refund_order.out_refund_no}',
            'status': 'PROCESSING',
        }

    def query_refund(self, *, out_refund_no):
        return {
            'out_refund_no': out_refund_no,
            'refund_id': f'mock_refund_{out_refund_no}',
            'amount': Decimal('0.00'),
            'success': True,
            'status': 'SUCCESS',
            'raw': {'out_refund_no': out_refund_no, 'status': 'SUCCESS'},
        }

    def parse_refund_notify(self, *, body, headers):
        payload = _json_body(body)
        return {
            'out_trade_no': payload.get('out_trade_no', ''),
            'out_refund_no': payload.get('out_refund_no', ''),
            'refund_id': payload.get('refund_id') or f"mock_refund_{payload.get('out_refund_no', '')}",
            'amount': Decimal(str(payload.get('amount', '0'))),
            'success': payload.get('refund_status', 'SUCCESS') == 'SUCCESS',
            'raw': payload,
        }


def _json_body(body):
    if isinstance(body, bytes):
        body = body.decode('utf-8')
    if not body:
        return {}
    return json.loads(body)


def _read_bytes(path):
    with open(path, 'rb') as handle:
        return handle.read()


def _yuan_to_fen(amount):
    return int((Decimal(amount) * Decimal('100')).quantize(Decimal('1')))


def _fen_to_yuan(amount):
    return (Decimal(str(amount)) / Decimal('100')).quantize(Decimal('0.01'))


def _header(headers, name):
    if hasattr(headers, 'get'):
        return headers.get(name) or headers.get(name.lower()) or headers.get(name.upper())
    return ''


def get_wechat_pay_gateway():
    # Force mock gateway for Django test runner to avoid external payment dependencies.
    if 'test' in sys.argv:
        return MockWechatPayGateway()
    pay_mode = getattr(settings, 'WECHAT_PAY_MODE', 'mock')
    if pay_mode == 'mock':
        return MockWechatPayGateway()
    if pay_mode == 'disabled':
        raise ValueError('WeChat Pay is disabled in the current environment.')
    return WechatPayGateway()
