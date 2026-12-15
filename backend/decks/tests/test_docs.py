from rest_framework import status
from rest_framework.test import APITestCase


class ApiDocsTests(APITestCase):
    def test_schema_is_public_and_lists_endpoints(self):
        response = self.client.get('/api/schema/', HTTP_ACCEPT='application/json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        schema = response.json()
        self.assertEqual(schema['info']['title'], 'exam-prep API')
        for path in [
            '/api/auth/login/',
            '/api/decks/',
            '/api/decks/{id}/generate/',
            '/api/decks/{id}/export/',
            '/api/decks/import/',
            '/api/decks/{id}/review/',
            '/api/cards/{id}/answer/',
            '/api/stats/',
        ]:
            self.assertIn(path, schema['paths'])
        self.assertIn('jwtAuth', schema['components']['securitySchemes'])

    def test_swagger_ui_is_served(self):
        response = self.client.get('/api/docs/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn(b'swagger', response.content.lower())
