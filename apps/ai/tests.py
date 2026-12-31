from django.test import SimpleTestCase

from apps.ai.services.parsers import parse_json_response


class ParseJsonResponseTests(SimpleTestCase):
    def test_raw_json(self):
        self.assertEqual(parse_json_response('{"a": 1}'), {'a': 1})

    def test_fenced_block(self):
        self.assertEqual(parse_json_response('Voici:\n```json\n{"a": [1, 2]}\n```'), {'a': [1, 2]})

    def test_trailing_comma(self):
        self.assertEqual(parse_json_response('Résultat: {"a": [1, 2,], "b": "x",}'), {'a': [1, 2], 'b': 'x'})

    def test_no_json(self):
        with self.assertRaises(ValueError):
            parse_json_response('Aucun résultat')

    def test_malformed_fenced_block(self):
        with self.assertRaises(ValueError):
            parse_json_response('```json\n{"a": }\n```')
