import hashlib
import hmac
import re
from unittest.mock import patch

from odoo.addons.point_of_sale.tests.test_frontend import TestPointOfSaleHttpCommon
from odoo.tests import tagged
from odoo.tools import file_open

ORDER_UUID = '2c48a3dd-26a6-4dae-90b7-d166aecccffe'
SECRET = 'webhook-test-secret'


@tagged('post_install', '-at_install')
class TestWebhookNotification(TestPointOfSaleHttpCommon):

    def _send_webhook(self):
        method = self.env['pos.payment.method'].create({
            'name': 'Mercado Pago test',
            'journal_id': self.company_data['default_journal_bank'].id,
            'mp_smart_payment': True,
        })
        # Bypass write(): it calls the Mercado Pago API to look up the terminal.
        self.env.flush_all()
        self.env.cr.execute(
            "UPDATE pos_payment_method SET use_payment_terminal='mercado_pago',"
            " mp_webhook_secret_key=%s WHERE id=%s", (SECRET, method.id))
        self.env.invalidate_all()
        self.main_pos_config.payment_method_ids = [(4, method.id)]
        self.main_pos_config.with_user(self.pos_user).open_ui()
        session = self.main_pos_config.current_session_id
        session.state = 'opened'
        self.env.flush_all()
        signed = "id:ord01test;request-id:req-1;ts:1700000000;"
        v1 = hmac.new(SECRET.encode(), signed.encode(), hashlib.sha256).hexdigest()
        sent = []
        with patch.object(self.env.registry['pos.config'], '_notify', lambda rec, *args, **kw: sent.append(args)):
            response = self.url_open(
                '/pos_mercado_pago/point-smart/notification'
                f'?data.external_reference={session.id}_{method.id}_{ORDER_UUID}'
                '&data.id=ORD01TEST&type=order',
                data={'x': '1'},
                headers={'X-Request-Id': 'req-1', 'X-Signature': f'ts=1700000000,v1={v1}'},
            )
        self.assertEqual(response.status_code, 200)
        messages = [a[1] for a in sent if a[0] == 'MERCADO_PAGO_LATEST_MESSAGE']
        self.assertEqual(len(messages), 1)
        return method, messages[0]

    def test_notification_identifies_the_payment(self):
        method, payload = self._send_webhook()
        self.assertEqual(payload, {
            'config_id': self.main_pos_config.id,
            'payment_method_id': method.id,
            'pos_order_uuid': ORDER_UUID,
        })

    def test_payload_covers_core_handler(self):
        """Guard: every payload key the core POS handler reads must be sent by us."""
        with file_open('pos_mercado_pago/static/src/app/pos_store.js') as f:
            source = f.read()
        self.assertIn('MERCADO_PAGO_LATEST_MESSAGE', source)
        required = set(re.findall(r'payload\.(\w+)', source))
        self.assertTrue(required, "Core handler changed shape: review this contract")
        _method, payload = self._send_webhook()
        self.assertFalse(required - set(payload), "Core POS expects keys our webhook does not send")
