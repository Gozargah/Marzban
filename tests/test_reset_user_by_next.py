"""Regression tests for crud.reset_user_by_next with optional plan fields.

NextPlanModel defaults both ``data_limit`` and ``expire`` to None, and a
user may also have no ``data_limit``. Applying such a plan used to raise
TypeError, which stopped the whole review job for every other user.

The module under test is loaded with its heavy imports stubbed out so the
tests run with the standard library only:

    python -m unittest tests.test_reset_user_by_next
"""

import importlib.util
import sys
import types
import unittest
from pathlib import Path


def _stub(name, **attrs):
    module = types.ModuleType(name)
    for key, value in attrs.items():
        setattr(module, key, value)
    sys.modules[name] = module
    return module


def _load_crud():
    class _DummyMeta(type):
        def __getattr__(cls, name):
            return dummy

    class dummy(metaclass=_DummyMeta):
        def __init__(self, *args, **kwargs):
            pass

        def __getattr__(self, name):
            return dummy

        def __call__(self, *args, **kwargs):
            return dummy()
    _stub("sqlalchemy", and_=dummy, delete=dummy, func=dummy, or_=dummy)
    _stub("sqlalchemy.orm", Query=dummy, Session=dummy, joinedload=dummy)
    _stub("sqlalchemy.sql")
    _stub("sqlalchemy.sql.functions", coalesce=dummy)
    _stub("app")
    _stub("app.db")
    _stub(
        "app.db.models",
        JWT=dummy, TLS=dummy, Admin=dummy, AdminUsageLogs=dummy,
        NextPlan=dummy, Node=dummy, NodeUsage=dummy, NodeUserUsage=dummy,
        NotificationReminder=dummy, Proxy=dummy, ProxyHost=dummy,
        ProxyInbound=dummy, ProxyTypes=dummy, System=dummy, User=dummy,
        UserTemplate=dummy, UserUsageResetLogs=type("Log", (), {"__init__": lambda self, **kw: None}),
    )
    _stub("app.models")
    _stub("app.models.admin", AdminCreate=dummy, AdminModify=dummy, AdminPartialModify=dummy)
    _stub("app.models.node", NodeCreate=dummy, NodeModify=dummy, NodeStatus=dummy, NodeUsageResponse=dummy)
    _stub("app.models.proxy", ProxyHost=dummy)
    _stub(
        "app.models.user",
        ReminderType=dummy, UserCreate=dummy, UserDataLimitResetStrategy=dummy,
        UserModify=dummy, UserResponse=dummy,
        UserStatus=types.SimpleNamespace(active=types.SimpleNamespace(value="active")),
        UserUsageResponse=dummy,
    )
    _stub("app.models.user_template", UserTemplateCreate=dummy, UserTemplateModify=dummy)
    _stub("app.utils")
    _stub("app.utils.helpers", calculate_expiration_days=dummy, calculate_usage_percent=dummy)
    _stub("config", NOTIFY_DAYS_LEFT=[], NOTIFY_REACHED_USAGE_PERCENT=[], USERS_AUTODELETE_DAYS=0)

    crud_path = Path(__file__).resolve().parents[1] / "app" / "db" / "crud.py"
    spec = importlib.util.spec_from_file_location("crud_under_test", crud_path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


crud = _load_crud()


class FakeDB:
    def add(self, obj):
        pass

    def delete(self, obj):
        pass

    def commit(self):
        pass

    def refresh(self, obj):
        pass


def apply_next_plan(old_limit, used, next_limit, next_expire, add_remaining=False):
    plan = types.SimpleNamespace(
        data_limit=next_limit, expire=next_expire, add_remaining_traffic=add_remaining
    )
    user = types.SimpleNamespace(
        next_plan=plan, data_limit=old_limit, used_traffic=used,
        expire=1, status="expired", node_usages=[],
    )
    crud.reset_user_by_next(FakeDB(), user)
    return user


class ResetUserByNextTest(unittest.TestCase):
    def test_next_plan_without_expire_does_not_expire(self):
        user = apply_next_plan(1000, 1000, 1000, None)
        self.assertEqual(user.data_limit, 1000)
        self.assertIsNone(user.expire)
        self.assertEqual(user.used_traffic, 0)
        self.assertIsNone(user.next_plan)

    def test_user_without_data_limit(self):
        user = apply_next_plan(None, 500, 1000, 3600)
        self.assertEqual(user.data_limit, 1000)
        self.assertGreater(user.expire, 0)

    def test_next_plan_without_data_limit_is_unlimited(self):
        user = apply_next_plan(1000, 200, None, 3600)
        self.assertIsNone(user.data_limit)
        self.assertGreater(user.expire, 0)

    def test_both_unlimited_and_no_expiry(self):
        user = apply_next_plan(None, 0, None, None)
        self.assertIsNone(user.data_limit)
        self.assertIsNone(user.expire)

    def test_finite_plan_keeps_existing_arithmetic(self):
        self.assertEqual(apply_next_plan(1000, 200, 1000, 3600, False).data_limit, 1800)
        self.assertEqual(apply_next_plan(1000, 200, 1000, 3600, True).data_limit, 1000)


if __name__ == "__main__":
    unittest.main()
