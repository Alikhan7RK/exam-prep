from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from rest_framework import status
from rest_framework.test import APITestCase

from decks.models import Deck
from decks.parser import MAX_FILE_SIZE


class GenerateFromFileTests(APITestCase):
    def setUp(self):
        user = get_user_model().objects.create_user('alice')
        self.client.force_authenticate(user)
        self.deck = Deck.objects.create(owner=user, title='Deck')
        self.url = f'/api/decks/{self.deck.pk}/generate/'

    def upload(self, name, content):
        return self.client.post(
            self.url, {'file': SimpleUploadedFile(name, content)}, format='multipart'
        )

    def test_txt_file_creates_cards(self):
        response = self.upload('notes.txt', b'Cell - unit of life\nQ: DNA?\nA: genetic code')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.json()['created'], 2)
        self.assertEqual(self.deck.cards.count(), 2)

    def test_markdown_file_with_bom_and_bullets(self):
        content = '﻿# Lecture 1\n\n- **Osmosis**: water movement\n* Ion — charged atom\n'
        response = self.upload('lecture.MD', content.encode('utf-8'))
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        questions = list(self.deck.cards.values_list('question', flat=True))
        self.assertEqual(questions, ['Osmosis', 'Ion'])

    def test_rejects_other_extensions(self):
        response = self.upload('notes.pdf', b'Cell - unit of life')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('file', response.json())
        self.assertEqual(self.deck.cards.count(), 0)

    def test_rejects_non_utf8_files(self):
        response = self.upload('notes.txt', b'Caf\xe9 - coffee')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('file', response.json())

    def test_rejects_files_that_are_too_large(self):
        response = self.upload('notes.txt', b'a' * (MAX_FILE_SIZE + 1))
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('file', response.json())

    def test_file_without_cards_is_rejected(self):
        response = self.upload('notes.txt', b'just prose, nothing to parse')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('notes', response.json())
