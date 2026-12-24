from unittest.mock import patch

from odoo.addons.pos_mercado_pago_smart.models.mercado_pago_pos_request import MercadoPagoPosRequestExtended
from odoo.tests import TransactionCase, tagged

QUEUED_ERROR = {'errors': [{
    'code': 'already_queued_order_on_terminal',
    'message': 'There is already a queued order on the terminal.',
    'details': ['order_id: ORD01TEST', 'status: created'],
}]}
UNKNOWN_ERROR = {'errors': [{
    'code': 'some_new_code',
    'message': 'Something new happened.',
    'details': ['detail one'],
}]}
INFOS = {
    'amount': 1299000,
    'additional_info': {
        'external_reference': '1_1_uuid',
        'idempotency_key': '1_1_uuid_1',
    },
}


@tagged('post_install', '-at_install')
class TestErrorMessages(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.method = cls.env['pos.payment.method'].create({
            'name': 'Mercado Pago test',
            'mp_smart_payment': True,
        })

    def _create_with_response(self, response, lang='en_US'):
        with patch.object(MercadoPagoPosRequestExtended, 'call_mercado_pago', return_value=response):
            return self.method.with_context(lang=lang).mp_payment_intent_create(INFOS)

    def test_queued_order_tells_the_cashier_what_to_do(self):
        result = self._create_with_response(QUEUED_ERROR)
        self.assertTrue(result['error'])
        self.assertIn('cancel the pending charge on the terminal', result['message'])
        self.assertIn('(Mercado Pago code: already_queued_order_on_terminal)', result['message'])
        self.assertNotIn('There is already a queued order', result['message'])

    def test_queued_order_documented_code_is_also_handled(self):
        response = {'errors': [dict(QUEUED_ERROR['errors'][0], code='already_queued_order_for_terminal')]}
        result = self._create_with_response(response)
        self.assertIn('cancel the pending charge on the terminal', result['message'])

    def test_queued_order_message_is_in_the_cashier_language(self):
        self.env['res.lang']._activate_lang('es_CL')
        result = self._create_with_response(QUEUED_ERROR, lang='es_CL')
        self.assertIn('cancelar en el terminal el cobro pendiente', result['message'])
        self.assertIn('(Código de Mercado Pago: already_queued_order_on_terminal)', result['message'])

    def test_unknown_error_keeps_the_raw_message(self):
        result = self._create_with_response(UNKNOWN_ERROR)
        self.assertIn('Código: some_new_code', result['message'])
        self.assertIn('Something new happened.', result['message'])
        self.assertIn('detail one', result['message'])
