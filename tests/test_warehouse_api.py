import csv
import io
import os
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Barrier
from unittest import TestCase
from unittest.mock import patch
from uuid import uuid4

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url

from app.main import create_app


PASSWORD = 'AlmacenDemo2026!'
ANDINA_KEY = {'X-Seller-Key': 'demo-venta-andina-local'}
ISTMO_KEY = {'X-Seller-Key': 'demo-venta-istmo-local'}
AUTOMATION_KEY = {'X-Automation-Key': 'demo-automatizacion-local'}
ANDINA = 1
ISTMO = 2


class FixedClock:
    def __init__(self):
        self.set(19, 45)

    def set(self, hour, minute=0, *, day=14):
        self.instant = datetime(2026, 12, day, hour, minute, tzinfo=timezone.utc)

    def __call__(self):
        return self.instant


class WarehouseApiTest(TestCase):
    def setUp(self):
        self.enterContext(patch.dict(os.environ, {
            'AUTOMATION_KEY': AUTOMATION_KEY['X-Automation-Key'],
            'SELLER_KEY_ANDINA': ANDINA_KEY['X-Seller-Key'],
            'SELLER_KEY_ISTMO': ISTMO_KEY['X-Seller-Key'],
        }))
        self.clock = FixedClock()
        app = create_app(
            database_url=self.database_url(),
            clock=self.clock,
            seed_demo=True,
            sample_demo=False,
        )
        self.api = self.enterContext(TestClient(app))
        self.operator = self.login('operador@demo.test')

    def database_url(self):
        postgres_url = os.environ.get('ALMACEN_TEST_POSTGRES_URL')
        if postgres_url:
            url = make_url(postgres_url)
            self.assertEqual(url.get_backend_name(), 'postgresql')
            schema = f'test_almacen_{uuid4().hex}'
            engine = create_engine(url)
            self.addCleanup(engine.dispose)
            with engine.begin() as connection:
                connection.execute(text(f'CREATE SCHEMA {schema}'))

            def drop_test_schema():
                with engine.begin() as connection:
                    connection.execute(text(f'DROP SCHEMA {schema} CASCADE'))

            self.addCleanup(drop_test_schema)
            options = f'{url.query.get("options", "")} -csearch_path={schema}'.strip()
            return url.update_query_dict({'options': options}).render_as_string(hide_password=False)

        scratch = Path(self.enterContext(TemporaryDirectory()))
        return f'sqlite:///{(scratch / "warehouse.db").as_posix()}'

    def login(self, email):
        result = self.api.post('/api/auth/login', json={'email': email, 'password': PASSWORD})
        self.assertTrue(result.is_success, result.text)
        return {'Authorization': f'Bearer {result.json()["token"]}'}

    def post(self, route, payload=None):
        response = self.api.post(f'/api/{route}', headers=self.operator, json=payload or {})
        self.assertTrue(response.is_success, response.text)
        return response.json()

    def workspace(self, identity=None):
        response = self.api.get('/api/workspace', headers=identity if identity is not None else self.operator)
        self.assertTrue(response.is_success, response.text)
        return response.json()

    def product(self, client_id=ANDINA, sku='QA-CAJA'):
        entry = self.post('products', {'client_id': client_id, 'sku': sku, 'name': 'Caja para pruebas'})
        return entry['id']

    def receipt(self, product_id, *, client_id=ANDINA, reference='REC-QA', expected=100, accepted=100, damaged=0):
        self.post('receipts', {
            'client_id': client_id,
            'product_id': product_id,
            'reference': reference,
            'expected': expected,
            'accepted': accepted,
            'damaged': damaged,
        })

    def place_order(self, product_id, *, client_id=ANDINA, reference='PED-QA', quantity=20):
        return self.post('orders', {
            'client_id': client_id,
            'external_id': reference,
            'buyer': 'Compras Pacífico',
            'country': 'Costa Rica',
            'items': [{'product_id': product_id, 'quantity': quantity}],
        })

    def inventory(self, product_id):
        product = next(entry for entry in self.workspace()['products'] if entry['id'] == product_id)
        return product['physical'], product['reserved'], product['available']

    def get_order(self, order_id):
        return next(entry for entry in self.workspace()['orders'] if entry['id'] == order_id)

    def prepare_order(self, order_id, packages=2):
        self.clock.set(20, 15)
        self.post('cuts/run')
        self.assertEqual(self.get_order(order_id)['status'], 'IN_PREPARATION')
        self.post(f'orders/{order_id}/pack', {'packages': packages})
        self.assertEqual(self.get_order(order_id)['status'], 'READY')

    def appointment(self, order_id, carrier='Expreso Faro', starts_at='2026-12-14T15:00:00-05:00'):
        return self.post(f'orders/{order_id}/appointment', {'carrier': carrier, 'starts_at': starts_at})

    def test_end_to_end_receipt_order_pickup_and_service_invoice(self):
        product = self.product()
        self.receipt(product)
        self.assertEqual(self.inventory(product), (100, 0, 100))

        order = self.place_order(product)
        order_id = order['id']
        self.assertEqual(order['status'], 'RESERVED')
        self.assertEqual(order['cut_date'], '2026-12-14')
        self.assertEqual(self.inventory(product), (100, 20, 80))

        self.prepare_order(order_id)
        self.assertEqual(self.get_order(order_id)['packages'], 2)
        self.appointment(order_id)
        self.post(f'orders/{order_id}/pickup', {'carrier': 'Expreso Faro'})
        self.assertEqual(self.get_order(order_id)['status'], 'PICKED_UP')
        self.assertEqual(self.inventory(product), (80, 0, 80))

        self.post('billing/storage', {'client_id': ANDINA, 'reference': 'ALM-QA', 'pallet_days': 2})
        self.post('invoices', {'client_id': ANDINA, 'period': '2026-12'})
        portal = self.workspace(self.login('andina@demo.test'))
        self.assertEqual(len(portal['pickups']), 1)
        self.assertEqual(portal['pickups'][0]['packages'], 2)
        self.assertTrue(portal['pickups'][0]['proof'])
        invoice, = portal['invoices']
        self.assertEqual(invoice['total_cents'], 1800)
        self.assertEqual(sorted(line['total_cents'] for line in invoice['lines']), [300, 400, 500, 600])

    def test_portal_enforces_customer_scope_in_reads_reports_and_mutations(self):
        andina_product = self.product(sku='AND-QA')
        istmo_product = self.product(ISTMO, 'IST-QA')
        self.receipt(andina_product, reference='AND-PRIVATE-QA')
        self.receipt(istmo_product, client_id=ISTMO, reference='IST-PRIVATE-QA')
        andina_session = self.login('andina@demo.test')

        scope = self.workspace(andina_session)
        self.assertEqual({client['id'] for client in scope['clients']}, {ANDINA})
        self.assertEqual({product['client_id'] for product in scope['products']}, {ANDINA})
        self.assertEqual({receipt['reference'] for receipt in scope['receipts']}, {'AND-PRIVATE-QA'})

        for route in ('workspace', 'reports/movements.csv'):
            with self.subTest(route=route):
                denied = self.api.get(f'/api/{route}', headers=andina_session, params={'client_id': ISTMO})
                self.assertIn(denied.status_code, {403, 404})

        denied = self.api.post('/api/cuts/run', headers=andina_session, json={})
        self.assertEqual(denied.status_code, 403)
        denied = self.api.get('/api/workspace')
        self.assertIn(denied.status_code, {401, 403})

    def test_order_cannot_reserve_another_clients_product(self):
        product = self.product(ISTMO, 'IST-QA')
        self.receipt(product, client_id=ISTMO)
        denied = self.api.post('/api/orders', headers=self.operator, json={
            'client_id': ANDINA,
            'external_id': 'PED-QA-AJENO',
            'buyer': 'Compras Pacífico',
            'country': 'Costa Rica',
            'items': [{'product_id': product, 'quantity': 20}],
        })
        self.assertIn(denied.status_code, {403, 404})
        self.assertEqual(self.inventory(product), (100, 0, 100))
        self.assertEqual(self.workspace()['orders'], [])

    def test_receipt_counts_only_accepted_merchandise_and_opens_an_incident(self):
        product = self.product()
        self.receipt(product, expected=10, accepted=7, damaged=2)
        self.assertEqual(self.inventory(product), (7, 0, 7))
        incidents = self.workspace()['incidents']
        self.assertTrue(incidents)
        self.assertTrue(all(incident['client_id'] == ANDINA for incident in incidents))
        incident_id = incidents[0]['id']
        self.post(f'incidents/{incident_id}/resolve')
        resolved = next(item for item in self.workspace()['incidents'] if item['id'] == incident_id)
        self.assertNotEqual(resolved['status'], incidents[0]['status'])

    def test_invalid_receipt_leaves_inventory_unchanged(self):
        product = self.product()
        response = self.api.post('/api/receipts', headers=self.operator, json={
            'client_id': ANDINA,
            'product_id': product,
            'reference': 'REC-INVALIDA',
            'expected': 10,
            'accepted': -1,
            'damaged': 0,
        })
        self.assertEqual(response.status_code, 422)
        self.assertEqual(self.inventory(product), (0, 0, 0))
        self.assertEqual(self.workspace()['receipts'], [])

    def test_shortage_leaves_all_lines_unreserved_until_retried(self):
        first = self.product(sku='QA-A')
        second = self.product(sku='QA-B')
        self.receipt(first, expected=10, accepted=10)

        order = self.post('orders', {
            'client_id': ANDINA,
            'external_id': 'PED-INSUFICIENTE',
            'buyer': 'Compras Pacífico',
            'country': 'Costa Rica',
            'items': [{'product_id': first, 'quantity': 7}, {'product_id': second, 'quantity': 2}],
        })
        self.assertEqual(order['status'], 'PENDING_STOCK')
        self.assertEqual(self.inventory(first), (10, 0, 10))
        self.assertEqual(self.inventory(second), (0, 0, 0))

        self.receipt(second, reference='REC-REPOSICION', expected=2, accepted=2)
        self.post(f'orders/{order["id"]}/reserve')
        self.assertEqual(self.get_order(order['id'])['status'], 'RESERVED')
        self.assertEqual(self.inventory(first), (10, 7, 3))
        self.assertEqual(self.inventory(second), (2, 2, 0))

    def test_cut_processes_eligible_orders_once_and_defers_boundary_order(self):
        product = self.product()
        self.receipt(product)
        early = self.place_order(product, reference='PED-ANTES')
        self.clock.set(20)
        late = self.place_order(product, reference='PED-EN-LIMITE')
        self.assertEqual(late['cut_date'], '2026-12-15')

        self.assertEqual(self.post('cuts/run')['processed'], 1)
        self.assertEqual(self.post('cuts/run')['processed'], 0)
        self.assertEqual(self.get_order(early['id'])['status'], 'IN_PREPARATION')
        self.assertEqual(self.get_order(late['id'])['status'], 'RESERVED')
        self.assertEqual(self.inventory(product), (100, 40, 60))

    def test_seller_retry_preserves_single_order_and_rejects_a_changed_payload(self):
        andina_product = self.product(sku='SKU-COMPARTIDO')
        istmo_product = self.product(ISTMO, 'SKU-COMPARTIDO')
        self.receipt(andina_product)
        self.receipt(istmo_product, client_id=ISTMO)
        route = '/api/integrations/orders'
        sale = {
            'external_id': 'EXT-QA-1',
            'buyer': 'Compras Pacífico',
            'country': 'Costa Rica',
            'items': [{'sku': 'SKU-COMPARTIDO', 'quantity': 20}],
        }
        denied = self.api.post(route, json=sale)
        self.assertIn(denied.status_code, {401, 403})

        registered = self.api.post(route, headers=ANDINA_KEY, json=sale)
        retry = self.api.post(route, headers=ANDINA_KEY, json=sale)
        self.assertTrue(registered.is_success, registered.text)
        self.assertTrue(retry.is_success, retry.text)
        self.assertEqual(retry.json()['id'], registered.json()['id'])
        changed = dict(sale, items=[{'sku': 'SKU-COMPARTIDO', 'quantity': 21}])
        self.assertEqual(self.api.post(route, headers=ANDINA_KEY, json=changed).status_code, 409)

        other_customer = self.api.post(route, headers=ISTMO_KEY, json=sale)
        self.assertTrue(other_customer.is_success, other_customer.text)
        self.assertNotEqual(other_customer.json()['id'], registered.json()['id'])
        self.assertEqual(len(self.workspace()['orders']), 2)
        self.assertEqual(self.inventory(andina_product), (100, 20, 80))
        self.assertEqual(self.inventory(istmo_product), (100, 20, 80))

    def test_two_concurrent_orders_never_reserve_the_same_last_units(self):
        product = self.product()
        self.receipt(product, expected=20, accepted=20)
        start = Barrier(2)

        def reserve(index):
            start.wait(timeout=5)
            return self.place_order(product, reference=f'PED-QA-CARRERA-{index}')['status']

        with ThreadPoolExecutor(max_workers=2) as executor:
            states = list(executor.map(reserve, range(2)))

        self.assertCountEqual(states, ['RESERVED', 'PENDING_STOCK'])
        self.assertEqual(self.inventory(product), (20, 20, 0))

    def test_appointment_capacity_and_rescheduling(self):
        product = self.product()
        self.receipt(product)
        first = self.place_order(product, reference='PED-GRUPO-1')['id']
        second = self.place_order(product, reference='PED-GRUPO-2')['id']
        self.prepare_order(first)
        self.prepare_order(second)
        self.appointment(first)

        denied = self.api.post(f'/api/orders/{second}/appointment', headers=self.operator, json={
            'carrier': 'Mensajería Bahía',
            'starts_at': '2026-12-14T20:00:00Z',
        })
        self.assertEqual(denied.status_code, 409)
        self.appointment(first, starts_at='2026-12-14T16:00:00-05:00')
        self.appointment(second, carrier='Mensajería Bahía')
        self.assertEqual({slot['order_id'] for slot in self.workspace()['appointments']}, {first, second})

    def test_reserved_order_cannot_book_a_window_before_its_cut(self):
        product = self.product()
        self.receipt(product)
        order_id = self.place_order(product)['id']
        before_cut = self.api.post(f'/api/orders/{order_id}/appointment', headers=self.operator, json={
            'carrier': 'Expreso Faro',
            'starts_at': '2026-12-14T14:00:00-05:00',
        })
        self.assertEqual(before_cut.status_code, 409)
        self.assertEqual(self.workspace()['appointments'], [])
        self.appointment(order_id)
        self.assertEqual(len(self.workspace()['appointments']), 1)

    def test_pickup_rejects_wrong_carrier_and_avoids_double_inventory_exit(self):
        product = self.product()
        self.receipt(product)
        order_id = self.place_order(product)['id']
        self.prepare_order(order_id)
        self.appointment(order_id)

        route = f'/api/orders/{order_id}/pickup'
        denied = self.api.post(route, headers=self.operator, json={'carrier': 'Empresa sin cita'})
        self.assertIn(denied.status_code, {403, 409, 422})
        self.assertEqual(self.inventory(product), (100, 20, 80))
        self.assertEqual(self.workspace()['pickups'], [])

        pickup = self.post(f'orders/{order_id}/pickup', {'carrier': 'Expreso Faro'})
        retry = self.api.post(route, headers=self.operator, json={'carrier': 'Expreso Faro'})
        self.assertTrue(retry.is_success, retry.text)
        self.assertEqual(retry.json()['proof'], pickup['proof'])
        self.assertEqual(self.inventory(product), (80, 0, 80))
        self.assertEqual(len(self.workspace()['pickups']), 1)

    def test_pickup_before_confirmed_window_preserves_order_and_stock(self):
        product = self.product()
        self.receipt(product)
        order_id = self.place_order(product)['id']
        self.prepare_order(order_id)
        self.appointment(order_id, starts_at='2026-12-14T16:00:00-05:00')

        response = self.api.post(f'/api/orders/{order_id}/pickup', headers=self.operator, json={
            'carrier': 'Expreso Faro',
        })
        self.assertIn(response.status_code, {403, 409, 422})
        self.assertEqual(self.get_order(order_id)['status'], 'READY')
        self.assertEqual(self.inventory(product), (100, 20, 80))

    def test_invoice_only_includes_unbilled_activity_for_selected_period(self):
        self.post('billing/storage', {'client_id': ANDINA, 'reference': 'ALM-1', 'pallet_days': 2})
        request = {'client_id': ANDINA, 'period': '2026-12'}
        wrong_period = self.api.post('/api/invoices', headers=self.operator, json={
            'client_id': ANDINA,
            'period': '2026-11',
        })
        self.assertIn(wrong_period.status_code, {404, 409, 422})
        self.post('invoices', request)
        self.api.post('/api/invoices', headers=self.operator, json=request)
        invoices = self.workspace()['invoices']
        self.assertEqual(len(invoices), 1)
        self.assertEqual(invoices[0]['total_cents'], 600)

    def test_movement_csv_filters_receipts_by_customer_and_local_date(self):
        product = self.product()
        self.clock.set(1, 30, day=15)
        self.receipt(product, reference='REC-EN-RANGO')
        endpoint = '/api/reports/movements.csv'
        included = self.api.get(endpoint, headers=self.operator, params={
            'client_id': ANDINA, 'from_date': '2026-12-14', 'to_date': '2026-12-14',
        })
        outside = self.api.get(endpoint, headers=self.operator, params={
            'client_id': ANDINA, 'from_date': '2026-12-15', 'to_date': '2026-12-15',
        })
        for response in (included, outside):
            self.assertTrue(response.is_success, response.text)
            self.assertIn('text/csv', response.headers['content-type'])
        rows = list(csv.DictReader(io.StringIO(included.content.decode('utf-8-sig'))))
        excluded_rows = list(csv.DictReader(io.StringIO(outside.content.decode('utf-8-sig'))))
        self.assertEqual(len(rows), 1)
        self.assertEqual(excluded_rows, [])

    def test_notifications_require_automation_key_and_acknowledge_once(self):
        self.receipt(self.product())
        route = '/api/integrations/notifications'
        denied = self.api.get(route, headers=ANDINA_KEY)
        self.assertIn(denied.status_code, {401, 403})

        response = self.api.get(route, headers=AUTOMATION_KEY)
        self.assertTrue(response.is_success, response.text)
        pending = response.json()
        self.assertTrue(pending)
        item = pending[0]
        for attribute in ('id', 'to', 'subject', 'body'):
            self.assertTrue(item[attribute])

        acknowledgment = f'{route}/{item["id"]}/sent'
        ack = self.api.post(acknowledgment, headers=AUTOMATION_KEY, json={})
        self.assertTrue(ack.is_success, ack.text)
        self.api.post(acknowledgment, headers=AUTOMATION_KEY, json={})
        self.assertNotIn(item['id'], {entry['id'] for entry in self.api.get(route, headers=AUTOMATION_KEY).json()})

    def test_new_client_gets_a_distinct_id_after_seed(self):
        client = self.post('clients', {
            'name': 'Pacífico Comercial',
            'code': 'PAC-QA',
            'email': 'contacto@pacifico.test',
        })
        self.assertNotIn(client['id'], {ANDINA, ISTMO})
        product = self.product(client['id'])
        self.receipt(product, client_id=client['id'])
        self.assertEqual(self.inventory(product), (100, 0, 100))

    def test_concurrent_invoicing_cannot_bill_the_same_charge_twice(self):
        self.post('billing/storage', {'client_id': ANDINA, 'reference': 'ALM-RACE', 'pallet_days': 2})
        start = Barrier(2)
        request = {'client_id': ANDINA, 'period': '2026-12'}

        def issue():
            start.wait(timeout=5)
            return self.api.post('/api/invoices', headers=self.operator, json=request)

        with ThreadPoolExecutor(max_workers=2) as executor:
            first = executor.submit(issue)
            second = executor.submit(issue)
            responses = (first.result(), second.result())

        self.assertEqual(sum(response.is_success for response in responses), 1)
        self.assertTrue(all(response.is_success or response.is_client_error for response in responses))
        invoices = self.workspace()['invoices']
        self.assertEqual([invoice['total_cents'] for invoice in invoices], [600])
