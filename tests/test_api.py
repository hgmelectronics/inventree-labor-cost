"""Tests for the edit calls, through InvenTree's web API."""

from base64 import b64encode
from decimal import Decimal
from unittest import mock

from django.contrib.auth.models import User
from django.core.management import call_command

from InvenTree.unit_test import InvenTreeAPITestCase
from part.models import Part
from plugin import registry

SLUG = 'labor-cost'
URL = f'/plugin/{SLUG}/'


def setUpModule():
    # The plugin's tables do not exist yet when the test process starts. They
    # are made here, by its own migrations, because SQLite cannot make tables
    # inside the transaction of a test case.
    registry.reload_plugins(full_reload=True, force_reload=True, collect=True)
    call_command('migrate', 'inventree_labor_cost', verbosity=0)


def models():
    """The plugin's models. Reloading the plugins replaces the classes."""
    from inventree_labor_cost import models as module

    return module


class LaborCase(InvenTreeAPITestCase):
    superuser = True

    def setUp(self):
        super().setUp()
        # Some tests send more requests in a second than InvenTree allows.
        patch = mock.patch('rest_framework.throttling.SimpleRateThrottle.allow_request', return_value=True)
        patch.start()
        self.addCleanup(patch.stop)

        registry.set_plugin_state(SLUG, True)
        self.assertIsNotNone(registry.get_plugin(SLUG, active=True))

        m = models()
        self.part = Part.objects.create(name='Controller', description='Built', IPN='T-1', assembly=True)
        self.other = Part.objects.create(name='Harness', description='Built', IPN='T-2', assembly=True)
        self.wipe = Part.objects.create(name='Wipe', description='Used up', IPN='T-3')
        self.process = m.Process.objects.create(name='Potting', rate_per_hour=36)
        self.unused = m.Process.objects.create(name='Unused', rate_per_hour=1)
        self.step = m.LaborStep.objects.create(part=self.part, process=self.process, seconds=90)
        self.extra = m.ExtraMaterial.objects.create(part=self.part, material=self.wipe, quantity=2)
        self.size = m.BuildSize.objects.create(part=self.part, batch_count=2, batch_size=5)

    def as_user(self, *roles):
        """Sign in without superuser or staff rights, with only these roles."""
        User.objects.filter(pk=self.user.pk).update(is_superuser=False, is_staff=False)
        self.clearRoles()
        for role in roles:
            self.assignRole(role)
        self.client.force_login(User.objects.get(pk=self.user.pk))

    def rows(self):
        """For each kind of row: its URL, its record, values to add, a change."""
        return {
            'process/': (self.unused, {'name': 'New', 'rate_per_hour': 5}, {'rate_per_hour': 6}),
            'labor-step/': (
                self.step, {'part': self.other.pk, 'process': self.process.pk, 'seconds': '1:30'}, {'count': 2},
            ),
            'extra-material/': (
                self.extra, {'part': self.other.pk, 'material': self.wipe.pk, 'quantity': 1}, {'quantity': 3},
            ),
            'build-size/': (self.size, {'part': self.other.pk, 'batch_size': 4}, {'batch_count': 3}),
        }

    def refused(self, url, field, **data):
        """POST is refused with a message about the field, which is returned."""
        response = self.post(URL + url, data, expected_code=400, format='json')
        self.assertEqual(list(response.data), [field])
        return str(response.data[field][0])


class RoleTests(LaborCase):
    def check(self, role, urls):
        """Only `role`.<permission> allows each action on these URLs."""
        for url in urls:
            row, new, change = self.rows()[url]
            detail = f'{URL}{url}{row.pk}/'
            actions = {
                'view': [('get', URL + url, None, 200), ('get', detail, None, 200)],
                'add': [('post', URL + url, new, 201)],
                'change': [('patch', detail, change, 200)],
                'delete': [('delete', detail, None, 204)],
            }
            other = 'bom' if role == 'pricing' else 'pricing'
            for permission, calls in actions.items():
                # InvenTree gives view to every role, and change to a role that
                # can add or delete, so those are left out of the refused roles.
                implied = {'view': list(actions), 'change': ['add', 'change', 'delete']}
                others = [f'{role}.{p}' for p in actions if p not in implied.get(permission, [permission])]
                for method, target, data, code in calls:
                    with self.subTest(url=url, permission=permission, method=method):
                        for roles in ([], [f'{other}.{p}' for p in actions], others):
                            self.as_user(*roles)
                            response = getattr(self, method)(target, data, expected_code=403, format='json')
                            self.assertIn('permission', str(response.data['detail']))
                        self.as_user(f'{role}.{permission}')
                        getattr(self, method)(target, data, expected_code=code, format='json')

    def test_pricing_role(self):
        self.check('pricing', ['process/'])

    def test_bom_role(self):
        self.check('bom', ['labor-step/', 'extra-material/', 'build-size/'])

    def test_staff_without_roles(self):
        self.as_user()
        User.objects.filter(pk=self.user.pk).update(is_staff=True)
        for url in self.rows():
            self.get(URL + url, expected_code=403)

    def test_signed_out(self):
        self.client.logout()
        for url in self.rows():
            self.assertEqual(self.client.get(URL + url).status_code, 401)
        # InvenTree takes API tokens at plugin addresses, but not passwords.
        password = b64encode(f'{self.username}:{self.password}'.encode()).decode()
        response = self.client.get(URL + 'process/', HTTP_AUTHORIZATION=f'Basic {password}')
        self.assertEqual(response.status_code, 401)


class EditTests(LaborCase):
    def test_add_read_change_delete(self):
        for url, (_, new, change) in self.rows().items():
            with self.subTest(url=url):
                pk = self.post(URL + url, new, expected_code=201, format='json').data['id']
                detail = f'{URL}{url}{pk}/'
                self.assertIn(pk, [row['id'] for row in self.get(URL + url).data])
                self.patch(detail, change, expected_code=200, format='json')
                row = self.get(detail).data
                for name, value in change.items():
                    self.assertEqual(row[name], value)
                self.delete(detail, expected_code=204)
                self.get(detail, expected_code=404)

    def test_row_contents(self):
        self.assertEqual(
            self.get(f'{URL}labor-step/{self.step.pk}/').json(),
            {
                'id': self.step.pk, 'part': self.part.pk, 'part_ipn': 'T-1', 'part_name': 'Controller',
                'process': self.process.pk, 'process_name': 'Potting', 'seconds': 90.0, 'count': 1.0,
                'per': 'item', 'notes': '', 'sort_order': 0,
            },
        )
        row = self.get(f'{URL}extra-material/{self.extra.pk}/').json()
        self.assertEqual((row['material_ipn'], row['quantity'], row['per']), ('T-3', 2.0, 'batch'))

    def test_put_and_options(self):
        url = f'{URL}process/{self.unused.pk}/'
        self.put(url, {'name': 'Renamed', 'rate_per_hour': '12.50'}, expected_code=200, format='json')
        self.assertEqual(self.get(url).json()['rate_per_hour'], 12.5)
        self.put(url, {'name': 'Renamed'}, expected_code=400, format='json')
        for path in self.rows():
            self.options(URL + path, expected_code=200)

    def test_filter_by_part(self):
        for url in ('labor-step/', 'extra-material/', 'build-size/'):
            with self.subTest(url=url):
                self.assertEqual(len(self.get(f'{URL}{url}?part={self.part.pk}').data), 1)
                self.assertEqual(len(self.get(f'{URL}{url}?part={self.other.pk}').data), 0)
                for bad in ('abc', 999999, 2**70):
                    self.assertIn('part', self.get(f'{URL}{url}?part={bad}', expected_code=400).data)

    def test_times(self):
        url = f'{URL}labor-step/{self.step.pk}/'
        for typed, seconds in (
            (45, 45), (2.5, 2.5), ('90', 90), ('1:30', 90), ('1:02:00', 3720), ('0:07.5', 7.5),
            ('2 min', 120), ('1 h 30 min', 5400), (0, 0),
        ):
            with self.subTest(typed=typed):
                self.assertEqual(self.patch(url, {'seconds': typed}, format='json').json()['seconds'], seconds)

    def test_refused_times(self):
        good = {'part': self.part.pk, 'process': self.process.pk}
        for typed, message in (
            ('soon', 'is not a time'), ('1:75', 'must be under 60'), ('-5', 'is not a time'), (-5, 'is not a time'),
            ('', 'Enter a time'), (None, 'null'), (True, 'is not a time'), ([], 'is not a time'),
            ('0.0001', 'decimal places'), ('9999999999', 'digits'), ('9' * 5000, 'too long'), ('NaN', 'is not a time'),
        ):
            with self.subTest(typed=str(typed)[:20]):
                self.assertIn(message, self.refused('labor-step/', 'seconds', **good, seconds=typed))
        self.assertIn('required', self.refused('labor-step/', 'seconds', **good))

    def test_refused_values(self):
        step = {'part': self.part.pk, 'process': self.process.pk, 'seconds': 1}
        extra = {'part': self.part.pk, 'material': self.wipe.pk, 'quantity': 1}
        for url, good, field, bad in (
            ('labor-step/', step, 'part', [999999, 2**70, 'x', None, True]),
            ('labor-step/', step, 'process', [999999, 'Potting', None]),
            ('labor-step/', step, 'count', [-1, 'x', 0.0001, None, 'NaN', 'Infinity', True]),
            ('labor-step/', step, 'per', ['Item', 'week', '', None]),
            ('labor-step/', step, 'sort_order', [-1, 1.5, 2**70]),
            ('extra-material/', extra, 'material', [999999, None]),
            ('extra-material/', extra, 'quantity', [-1, 'x', None, 0.000001]),
            ('build-size/', {'part': self.other.pk}, 'batch_count', [0, -1, 1.5, None, 2**70]),
            ('build-size/', {'part': self.other.pk}, 'batch_size', [0, 'x']),
            ('process/', {'name': 'New', 'rate_per_hour': 1}, 'rate_per_hour', [-1, 'x', 1.005, None, 10**9]),
            ('process/', {'name': 'New', 'rate_per_hour': 1}, 'name', ['', '  ', None, 'x' * 101, 'a\x00b']),
        ):
            for value in bad:
                with self.subTest(url=url, field=field, value=str(value)[:20]):
                    self.refused(url, field, **{**good, field: value})
        self.assertIn('already exists', self.refused('process/', 'name', name='Potting', rate_per_hour=1))
        self.assertIn('already exists', self.refused('build-size/', 'part', part=self.part.pk))
        for content in ('[1]', '"x"', 'null', '{'):
            for url in self.rows():
                with self.subTest(url=url, content=content):
                    response = self.client.post(URL + url, content, content_type='application/json')
                    self.assertEqual(response.status_code, 400)

    def test_process_in_use(self):
        url = f'{URL}process/{self.process.pk}/'
        response = self.delete(url, expected_code=400)
        self.assertEqual(response.data['detail'], 'Potting cannot be deleted: 1 labor step uses it.')
        self.get(url, expected_code=200)
        self.step.delete()
        self.delete(url, expected_code=204)


class EstimateTests(LaborCase):
    def test_follows_the_edits(self):
        url = f'{URL}part/{self.part.pk}/estimate/'
        self.assertAlmostEqual(self.get(url).json()['labor_cost_own'], 0.9)
        # A cost sent with a row is not stored: the estimate stays calculated.
        self.patch(f'{URL}labor-step/{self.step.pk}/', {'seconds': '3 min', 'cost': 99}, format='json')
        self.assertAlmostEqual(self.get(url).json()['labor_cost_own'], 1.8)

    def test_does_not_touch_pricing(self):
        before = self.part.pricing.overall_min
        self.patch(f'{URL}process/{self.process.pk}/', {'rate_per_hour': 72}, format='json')
        self.assertEqual(Part.objects.get(pk=self.part.pk).pricing.overall_min, before)


class ReloadTests(LaborCase):
    def test_works_after_the_plugins_reload(self):
        registry.reload_plugins(full_reload=True, force_reload=True, collect=True)
        row = self.post(
            URL + 'labor-step/',
            {'part': self.other.pk, 'process': self.process.pk, 'seconds': 5}, expected_code=201, format='json',
        ).data
        self.assertEqual(models().LaborStep.objects.get(pk=row['id']).seconds, Decimal(5))
