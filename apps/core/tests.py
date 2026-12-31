import importlib
import os
from unittest import mock

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings

User = get_user_model()


class SettingsEnvTests(TestCase):
    def _load_settings(self, **env):
        import config.settings as module

        with mock.patch.dict(os.environ, env, clear=False):
            return importlib.reload(module)

    def tearDown(self):
        # Restore the module to its environment-driven state.
        import config.settings as module

        importlib.reload(module)

    def test_defaults_unchanged(self):
        env = {k: v for k, v in os.environ.items() if k not in ('SQLITE_PATH', 'DJANGO_ALLOWED_HOSTS')}
        with mock.patch.dict(os.environ, env, clear=True):
            import config.settings as module

            loaded = importlib.reload(module)
        self.assertEqual(loaded.ALLOWED_HOSTS, ['localhost', '127.0.0.1'])
        self.assertEqual(loaded.DATABASES['default']['NAME'], loaded.BASE_DIR / 'db.sqlite3')

    def test_env_overrides(self):
        loaded = self._load_settings(DJANGO_ALLOWED_HOSTS='api, other', SQLITE_PATH='/data/db.sqlite3')
        self.assertEqual(loaded.ALLOWED_HOSTS, ['localhost', '127.0.0.1', 'api', 'other'])
        self.assertEqual(loaded.DATABASES['default']['NAME'], '/data/db.sqlite3')


@override_settings(DEBUG=True)
class SeedDemoDataTests(TestCase):
    def _run(self, **opts):
        from io import StringIO

        from django.core.management import call_command

        out = StringIO()
        call_command('seed_demo_data', stdout=out, **opts)
        return out.getvalue()

    def test_nominal_creation(self):
        from apps.applications.models import Application
        from apps.jobs.models import JobMatch, JobOffer

        out = self._run(password='x-test-pw')
        self.assertIn('Created 15 offers, 15 applications', out)
        demo = User.objects.get(username='demo')
        self.assertTrue(demo.check_password('x-test-pw'))
        self.assertTrue(demo.candidate.main_skills)
        self.assertEqual(JobOffer.objects.filter(user=demo).count(), 15)
        self.assertEqual(Application.objects.count(), 15)
        for offer in JobOffer.objects.filter(user=demo):
            self.assertEqual(offer.application.count(), 1)
        self.assertEqual(
            set(Application.objects.values_list('status', flat=True)),
            {s.value for s in Application.Status},
        )
        self.assertTrue(JobMatch.objects.exists())
        for match in JobMatch.objects.all():
            self.assertTrue(0 <= match.score <= 100)

    def test_generated_password_shown_once(self):
        out = self._run()
        self.assertIn('password (shown once)', out)
        out = self._run()
        self.assertNotIn('password', out)

    def test_idempotent(self):
        from apps.applications.models import Application
        from apps.jobs.models import JobMatch, JobOffer

        self._run()
        counts = (JobOffer.objects.count(), Application.objects.count(), JobMatch.objects.count())
        self._run()
        self.assertEqual(counts, (JobOffer.objects.count(), Application.objects.count(), JobMatch.objects.count()))

    def test_reset_keeps_other_users(self):
        from apps.jobs.models import JobOffer

        self._run()
        other = User.objects.create_user('other', password='pw')
        JobOffer.objects.create(user=other, title='Mine', raw_description='x')
        old_ids = set(JobOffer.objects.filter(user__username='demo').values_list('id', flat=True))
        self._run(reset=True, offers=6)
        new = JobOffer.objects.filter(user__username='demo')
        self.assertEqual(new.count(), 6)
        self.assertFalse(old_ids & set(new.values_list('id', flat=True)))
        self.assertEqual(JobOffer.objects.filter(user=other).count(), 1)

    def test_debug_guard(self):
        from django.core.management.base import CommandError

        with override_settings(DEBUG=False):
            with self.assertRaises(CommandError):
                self._run()
            self._run(force=True)
        self.assertTrue(User.objects.filter(username='demo').exists())

    def test_deterministic_with_seed(self):
        from apps.jobs.models import JobOffer

        def snapshot():
            return list(
                JobOffer.objects.order_by('id').values_list('title', 'application__status')
            )

        self._run(seed=7)
        first = snapshot()
        User.objects.filter(username='demo').delete()
        self._run(seed=7)
        self.assertEqual(first, snapshot())
