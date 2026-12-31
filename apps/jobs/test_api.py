from unittest.mock import patch

import requests
from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase

from apps.applications.models import Application
from apps.jobs.models import JobOffer
from apps.jobs.services.importers.html_fetcher import FetchError

User = get_user_model()
LIST_URL = '/api/jobs/'
IMPORT_URL = '/api/jobs/import-url/'
FETCH = 'apps.jobs.services.job_importer.fetch_html'

ANALYSIS = (
    '{"required_skills": ["Angular", "TypeScript"], "nice_to_have_skills": ["Ionic"],'
    ' "extracted_skills": ["Angular", "TypeScript", "Ionic"], "seniority": "senior",'
    ' "business_domain": "SaaS", "ai_summary": "Un résumé.", "red_flag": ["Astreintes"]}'
)

LINKEDIN_HTML = (
    '<html><head><meta property="og:title" content="Dev Angular"></head><body><p>'
    + 'Une description suffisamment longue pour passer le seuil de cent caractères. ' * 3
    + '</p></body></html>'
)


class LLMMockMixin:
    """Neutralise OpenAI et LLMClient.chat : aucun appel réseau possible."""

    llm_response = ANALYSIS

    def setUp(self):
        super().setUp()
        for target, kwargs in (
            ('apps.ai.services.llm_client.OpenAI', {}),
            ('apps.ai.services.llm_client.LLMClient.chat', {'return_value': self.llm_response}),
        ):
            patcher = patch(target, **kwargs)
            mock = patcher.start()
            self.addCleanup(patcher.stop)
            if target.endswith('.chat'):
                self.chat = mock


class ImportUrlApiTests(LLMMockMixin, APITestCase):
    def setUp(self):
        super().setUp()
        self.user = User.objects.create_user('a', password='pw')
        self.client.force_authenticate(self.user)

    def post(self, url='https://www.linkedin.com/jobs/view/1'):
        return self.client.post(IMPORT_URL, {'url': url}, format='json')

    @patch(FETCH, return_value=LINKEDIN_HTML)
    def test_success(self, _fetch):
        response = self.post()
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data['title'], 'Dev Angular')
        self.assertEqual(response.data['source'], 'LinkedIn')
        job = JobOffer.objects.get()
        self.assertEqual(job.user, self.user)
        self.assertEqual(Application.objects.filter(job_offer=job).count(), 1)
        self.assertEqual(Application.objects.get().status, Application.Status.SAVED)
        self.assertEqual(job.required_skills, ['Angular', 'TypeScript'])
        self.assertEqual(job.nice_to_have_skills, ['Ionic'])
        self.assertEqual(job.extracted_skills, ['Angular', 'TypeScript', 'Ionic'])
        self.assertEqual(job.seniority, 'senior')
        self.assertEqual(job.business_domain, 'SaaS')
        self.assertEqual(job.ai_summary, 'Un résumé.')
        self.assertEqual(job.red_flag, ['Astreintes'])
        self.assertEqual(response.data['required_skills'], ['Angular', 'TypeScript'])

    @patch(FETCH, return_value='<html><body><h1>Titre HW</h1><p>Texte</p></body></html>')
    def test_hellowork_success(self, _fetch):
        response = self.post('https://www.hellowork.com/fr-fr/emplois/1.html')
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data['source'], 'HelloWork')
        self.assertEqual(response.data['title'], 'Titre HW')

    def assert_import_failed(self, response):
        self.assertEqual(response.status_code, 422)
        self.assertEqual(response.data['message'], 'Import impossible')
        self.assertIn('detail', response.data)

    def test_connection_error(self):
        with patch(FETCH, side_effect=requests.exceptions.ConnectionError('down')):
            self.assert_import_failed(self.post())
        self.assertEqual(JobOffer.objects.count(), 0)

    def test_timeout(self):
        with patch(FETCH, side_effect=requests.exceptions.Timeout('slow')):
            self.assert_import_failed(self.post())
        self.assertEqual(JobOffer.objects.count(), 0)

    def test_http_status_errors(self):
        # Chemin réel de fetch_html avec requests.get simulé.
        for code in (404, 500):
            with patch('apps.jobs.services.importers.html_fetcher.requests.get') as get:
                get.return_value.status_code = code
                self.assert_import_failed(self.post())
        self.assertEqual(JobOffer.objects.count(), 0)

    def test_fetch_error_detail(self):
        with patch(FETCH, side_effect=FetchError('Status code: 404')):
            response = self.post()
        self.assert_import_failed(response)
        self.assertIn('404', response.data['detail'])

    @patch(FETCH, return_value='<html><body>Connexion</body></html>')
    def test_linkedin_login_wall(self, _fetch):
        self.assert_import_failed(self.post())
        self.assertEqual(JobOffer.objects.count(), 0)

    def test_invalid_url(self):
        for value in ('pas une url', ''):
            response = self.client.post(IMPORT_URL, {'url': value}, format='json')
            self.assertEqual(response.status_code, 400, value)
        self.assertEqual(self.client.post(IMPORT_URL, {}, format='json').status_code, 400)

    @patch(FETCH, return_value=LINKEDIN_HTML)
    def test_llm_not_json(self, _fetch):
        self.chat.return_value = 'Désolé, je ne peux pas.'
        self.assert_import_failed(self.post())
        # Comportement actuel documenté : l'offre et l'Application restent en base
        # (ticket séparé prévu pour l'atomicité).
        self.assertEqual(JobOffer.objects.count(), 1)
        self.assertEqual(Application.objects.count(), 1)

    @patch(FETCH, return_value=LINKEDIN_HTML)
    def test_llm_json_missing_keys(self, _fetch):
        self.chat.return_value = '{"required_skills": []}'
        self.assert_import_failed(self.post())

    def test_unauthenticated(self):
        self.client.force_authenticate(None)
        self.assertIn(self.post().status_code, (401, 403))


class JobOfferCrudTests(LLMMockMixin, APITestCase):
    def test_create_creates_application(self):
        user = User.objects.create_user('a', password='pw')
        self.client.force_authenticate(user)
        response = self.client.post(
            LIST_URL, {'title': 'Dev', 'raw_description': 'x'}, format='json'
        )
        self.assertEqual(response.status_code, 201, response.content)
        job = JobOffer.objects.get()
        self.assertEqual(job.user, user)
        self.assertEqual(Application.objects.filter(job_offer=job).count(), 1)


class JobOfferIsolationTests(LLMMockMixin, APITestCase):
    def setUp(self):
        super().setUp()
        self.a = User.objects.create_user('a', password='pw')
        self.b = User.objects.create_user('b', password='pw')
        self.job = JobOffer.objects.create(user=self.a, title='Secret', raw_description='x')
        self.detail = f'{LIST_URL}{self.job.pk}/'

    def test_owner_can_get(self):
        self.client.force_authenticate(self.a)
        self.assertEqual(self.client.get(self.detail).status_code, 200)

    def test_other_user_gets_404(self):
        self.client.force_authenticate(self.b)
        self.assertEqual(self.client.get(self.detail).status_code, 404)
        self.assertEqual(self.client.patch(self.detail, {'title': 'Hack'}, format='json').status_code, 404)
        self.assertEqual(self.client.delete(self.detail).status_code, 404)
        for action in ('analyze', 'match', 'generate-cover-letter', 'generate-interview-prep'):
            response = self.client.post(f'{self.detail}{action}/', {}, format='json')
            self.assertEqual(response.status_code, 404, action)
        self.job.refresh_from_db()
        self.assertEqual(self.job.title, 'Secret')
        self.assertEqual(JobOffer.objects.count(), 1)
        self.chat.assert_not_called()

    def test_list_only_own_offers(self):
        JobOffer.objects.create(user=self.b, title='Mine', raw_description='x')
        self.client.force_authenticate(self.b)
        titles = [r['title'] for r in self.client.get(LIST_URL).data['results']]
        self.assertEqual(titles, ['Mine'])

    def test_unauthenticated(self):
        self.assertIn(self.client.get(LIST_URL).status_code, (401, 403))
        self.assertIn(self.client.get(self.detail).status_code, (401, 403))
        self.assertIn(self.client.post(f'{self.detail}analyze/').status_code, (401, 403))
        self.chat.assert_not_called()


class JobOfferActionsTests(LLMMockMixin, APITestCase):
    """Les actions IA fonctionnent pour le propriétaire, avec un LLM simulé."""

    def setUp(self):
        super().setUp()
        self.user = User.objects.create_user('a', password='pw')
        self.client.force_authenticate(self.user)
        self.job = JobOffer.objects.create(user=self.user, title='Dev', raw_description='x')
        self.detail = f'{LIST_URL}{self.job.pk}/'

    def test_analyze(self):
        response = self.client.post(f'{self.detail}analyze/')
        self.assertEqual(response.status_code, 200)
        self.job.refresh_from_db()
        self.assertEqual(self.job.required_skills, ['Angular', 'TypeScript'])
        self.chat.assert_called_once()

    def test_match(self):
        self.job.required_skills = ['Angular', 'Go']
        self.job.save()
        candidate = self.user.candidate
        candidate.main_skills = ['Angular']
        candidate.save()
        response = self.client.post(f'{self.detail}match/')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['match']['score'], 50)
        self.assertEqual(response.data['match']['missing_skills'], ['Go'])
        self.chat.assert_not_called()

    def test_generate_cover_letter(self):
        self.chat.return_value = 'Bonjour'
        response = self.client.post(f'{self.detail}generate-cover-letter/', {}, format='json')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['data']['content'], 'Bonjour')

    def test_generate_interview_prep(self):
        self.chat.return_value = '{"questions": ["q"]}'
        response = self.client.post(f'{self.detail}generate-interview-prep/', {}, format='json')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['data']['content'], {'questions': ['q']})


class JobOfferPaginationTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user('a', password='pw')
        self.other = User.objects.create_user('b', password='pw')
        self.client.force_authenticate(self.user)
        for i in range(12):
            JobOffer.objects.create(user=self.user, title=f'Job {i}', raw_description='x')
        for i in range(5):
            JobOffer.objects.create(user=self.other, title=f'Other {i}', raw_description='x')

    def test_first_page(self):
        data = self.client.get(LIST_URL).data
        self.assertEqual(set(data), {'has_next', 'has_previous', 'results'})
        self.assertEqual(len(data['results']), 10)
        self.assertTrue(data['has_next'])
        self.assertFalse(data['has_previous'])

    def test_second_page(self):
        data = self.client.get(LIST_URL, {'page': 2}).data
        self.assertEqual(len(data['results']), 2)
        self.assertFalse(data['has_next'])
        self.assertTrue(data['has_previous'])
        self.assertTrue(all(r['title'].startswith('Job') for r in data['results']))
