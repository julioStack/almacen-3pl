from datetime import date, datetime, time, timezone
from unittest import TestCase

from app.domain import amount_cents, cut_date_for


class DomainRulesTest(TestCase):
    def test_orders_just_before_cut_stay_in_the_same_day(self):
        instant = datetime(2026, 12, 14, 19, 59, 59, tzinfo=timezone.utc)
        self.assertEqual(cut_date_for(instant), date(2026, 12, 14))

    def test_exactly_at_cut_uses_the_next_day(self):
        instant = datetime(2026, 12, 14, 20, 0, tzinfo=timezone.utc)
        self.assertEqual(cut_date_for(instant), date(2026, 12, 15))

    def test_cut_accounts_for_local_date_when_utc_already_changed_day(self):
        instant = datetime(2026, 12, 15, 1, 0, tzinfo=timezone.utc)
        self.assertEqual(cut_date_for(instant), date(2026, 12, 15))

    def test_cut_time_can_be_configured(self):
        instant = datetime(2026, 12, 14, 16, 30, tzinfo=timezone.utc)
        self.assertEqual(cut_date_for(instant, cutoff=time(11, 30)), date(2026, 12, 15))

    def test_price_uses_exact_integer_cents(self):
        result = amount_cents(3, 107)
        self.assertEqual(result, 321)
        self.assertIs(type(result), int)
