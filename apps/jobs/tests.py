from datetime import timedelta

from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework.test import APITestCase

from apps.applications.models import Application
from apps.jobs.models import JobMatch, JobOffer

User = get_user_model()
URL = '/api/jobs/'


class JobOfferListFilterTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user('a', password='pw')
        self.other = User.objects.create_user('b', password='pw')
        self.client.force_authenticate(self.user)

    def make(self, title, company='Acme', user=None, status=None, scores=()):
        job = JobOffer.objects.create(user=user or self.user, title=title, company=company, raw_description='x')
        if status:
            Application.objects.create(job_offer=job, status=status)
        base = timezone.now()
        for i, score in enumerate(scores):
            match = JobMatch.objects.create(job_offer=job, score=score)
            JobMatch.objects.filter(pk=match.pk).update(created_at=base + timedelta(minutes=i))
        return job

    def titles(self, **params):
        response = self.client.get(URL, params)
        self.assertEqual(response.status_code, 200)
        return sorted(r['title'] for r in response.data['results'])

    def test_no_params_unchanged(self):
        self.make('One')
        self.make('Two', user=self.other)
        response = self.client.get(URL)
        self.assertEqual([r['title'] for r in response.data['results']], ['One'])
        self.assertFalse(response.data['has_next'])
        self.assertFalse(response.data['has_previous'])

    def test_search_title_company_case_insensitive(self):
        self.make('Django Dev', company='Foo')
        self.make('Other', company='DjangoCorp')
        self.make('Java', company='Bar')
        self.assertEqual(self.titles(q='django'), ['Django Dev', 'Other'])
        self.assertEqual(self.titles(q='zzz'), [])

    def test_isolation(self):
        self.make('Mine')
        self.make('Mine too', user=self.other, status='APPLIED', scores=[99])
        self.assertEqual(self.titles(q='Mine'), ['Mine'])
        self.assertEqual(self.titles(status='APPLIED'), [])
        self.assertEqual(self.titles(min_score=0), [])

    def test_status_filter(self):
        self.make('A', status='APPLIED')
        self.make('S', status='SAVED')
        self.assertEqual(self.titles(status='APPLIED'), ['A'])

    def test_invalid_status(self):
        response = self.client.get(URL, {'status': 'NOPE'})
        self.assertEqual(response.status_code, 400)
        self.assertIn('status', response.data)

    def test_min_score(self):
        self.make('High', scores=[80])
        self.make('Low', scores=[40])
        self.make('None')
        self.assertEqual(self.titles(min_score=70), ['High'])
        self.assertEqual(self.titles(), ['High', 'Low', 'None'])

    def test_min_score_uses_latest_match(self):
        self.make('Dropped', scores=[90, 30])
        self.make('Risen', scores=[30, 90])
        self.assertEqual(self.titles(min_score=70), ['Risen'])

    def test_invalid_min_score(self):
        for value in ('abc', '101', '-1', '5.5'):
            response = self.client.get(URL, {'min_score': value})
            self.assertEqual(response.status_code, 400, value)

    def test_invalid_page(self):
        self.assertEqual(self.client.get(URL, {'page': 'x'}).status_code, 400)
        self.assertEqual(self.client.get(URL, {'page': 0}).status_code, 400)

    def test_combined(self):
        self.make('Django A', status='APPLIED', scores=[80])
        self.make('Django B', status='SAVED', scores=[80])
        self.make('Django C', status='APPLIED', scores=[10])
        self.make('Java D', status='APPLIED', scores=[80])
        self.assertEqual(self.titles(q='django', status='APPLIED', min_score=70), ['Django A'])

    def test_no_duplicates(self):
        job = self.make('Dup', status='APPLIED', scores=[80, 85])
        Application.objects.create(job_offer=job, status='APPLIED')
        response = self.client.get(URL, {'status': 'APPLIED', 'min_score': 50})
        self.assertEqual(len(response.data['results']), 1)

    def test_pagination_on_filtered_set(self):
        for i in range(11):
            self.make(f'Match {i}')
        self.make('Other')
        page1 = self.client.get(URL, {'q': 'match'}).data
        self.assertEqual(len(page1['results']), 10)
        self.assertTrue(page1['has_next'])
        self.assertFalse(page1['has_previous'])
        page2 = self.client.get(URL, {'q': 'match', 'page': 2}).data
        self.assertEqual(len(page2['results']), 1)
        self.assertFalse(page2['has_next'])
        self.assertTrue(page2['has_previous'])
