from pathlib import Path
from unittest.mock import MagicMock, patch

import requests
from django.test import SimpleTestCase

from apps.jobs.models import JobOffer
from apps.jobs.services.importers.generic_parser import parse_generic_job
from apps.jobs.services.importers.hellowork_parser import parse_hellowork_job
from apps.jobs.services.importers.html_fetcher import FetchError, fetch_html
from apps.jobs.services.importers.linkedin_parser import LinkedInExtractionError, parse_linkedin_job
from apps.jobs.services.importers.source_detector import detect_source

FIXTURES = Path(__file__).parent / 'fixtures_html'


def load(name):
    return (FIXTURES / name).read_text(encoding='utf-8')


class SourceDetectorTests(SimpleTestCase):
    def test_linkedin(self):
        self.assertEqual(detect_source('https://www.linkedin.com/jobs/view/123'), JobOffer.Source.LINKEDIN)

    def test_hellowork(self):
        self.assertEqual(detect_source('https://www.hellowork.com/fr-fr/emplois/1.html'), JobOffer.Source.HELLOWORK)

    def test_other(self):
        self.assertEqual(detect_source('https://example.com/jobs/1'), JobOffer.Source.OTHER)

    def test_case_insensitive(self):
        self.assertEqual(detect_source('https://WWW.LinkedIn.com/jobs/1'), JobOffer.Source.LINKEDIN)


class ParserTests(SimpleTestCase):
    def test_linkedin_nominal(self):
        url = 'https://www.linkedin.com/jobs/view/1'
        job = parse_linkedin_job(load('linkedin_job.html'), url, JobOffer.Source.LINKEDIN)
        self.assertEqual(job.title, 'Développeur Angular Senior - Exemple SA')
        self.assertGreater(len(job.description), 100)
        self.assertEqual(job.source, 'LinkedIn')
        self.assertEqual(job.url, url)

    def test_linkedin_too_poor(self):
        with self.assertRaises(LinkedInExtractionError):
            parse_linkedin_job(load('linkedin_login_wall.html'), 'https://linkedin.com/x', JobOffer.Source.LINKEDIN)

    def test_hellowork_title_from_h1(self):
        job = parse_hellowork_job(load('hellowork_job.html'), 'https://hellowork.com/1', JobOffer.Source.HELLOWORK)
        self.assertEqual(job.title, 'Développeuse Front-end Angular')
        self.assertEqual(job.source, 'HelloWork')
        self.assertIn('Exemple SAS recrute', job.description)

    def test_hellowork_title_falls_back_to_og_title(self):
        html = '<html><head><meta property="og:title" content="Titre og"></head><body><p>x</p></body></html>'
        job = parse_hellowork_job(html, 'https://hellowork.com/1', JobOffer.Source.HELLOWORK)
        self.assertEqual(job.title, 'Titre og')

    def test_hellowork_description_truncated(self):
        html = f'<html><body><h1>T</h1><p>{"mot " * 3000}</p></body></html>'
        job = parse_hellowork_job(html, 'https://hellowork.com/1', JobOffer.Source.HELLOWORK)
        self.assertEqual(len(job.description), 5000)

    def test_generic(self):
        job = parse_generic_job(load('hellowork_job.html'), 'https://example.com/1', JobOffer.Source.OTHER)
        self.assertEqual(job.title, 'Développeuse Front-end Angular')
        self.assertEqual(job.source, 'Other')
        self.assertIn('Exemple SAS recrute', job.description)


class HtmlFetcherTests(SimpleTestCase):
    @patch('apps.jobs.services.importers.html_fetcher.requests.get')
    def test_returns_text(self, get):
        get.return_value = MagicMock(status_code=200, text='<html>ok</html>')
        self.assertEqual(fetch_html('https://example.com'), '<html>ok</html>')

    @patch('apps.jobs.services.importers.html_fetcher.requests.get')
    def test_http_errors_raise_fetch_error(self, get):
        for code in (404, 500):
            get.return_value = MagicMock(status_code=code, text='')
            with self.assertRaises(FetchError):
                fetch_html('https://example.com')

    @patch('apps.jobs.services.importers.html_fetcher.requests.get')
    def test_requests_exceptions_propagate(self, get):
        for exc in (requests.exceptions.ConnectionError, requests.exceptions.Timeout):
            get.side_effect = exc('boom')
            with self.assertRaises(exc):
                fetch_html('https://example.com')
