from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from rest_framework import status
from rest_framework.test import APITestCase

from decks.models import Deck
from decks.parser import MAX_FILE_SIZE, MAX_PDF_SIZE


def make_pdf(lines):
    """Build a minimal one-page PDF that shows ``lines`` of text."""
    def escape(text):
        return text.replace('\\', '\\\\').replace('(', '\\(').replace(')', '\\)')

    content = 'BT /F1 12 Tf 72 720 Td 16 TL\n'
    content += ''.join(f'({escape(line)}) Tj T*\n' for line in lines)
    content += 'ET'
    objects = [
        '<< /Type /Catalog /Pages 2 0 R >>',
        '<< /Type /Pages /Kids [3 0 R] /Count 1 >>',
        '<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] '
        '/Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>',
        f'<< /Length {len(content)} >>\nstream\n{content}\nendstream',
        '<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>',
    ]
    pdf = '%PDF-1.4\n'
    offsets = []
    for number, body in enumerate(objects, start=1):
        offsets.append(len(pdf))
        pdf += f'{number} 0 obj\n{body}\nendobj\n'
    xref = len(pdf)
    pdf += f'xref\n0 {len(objects) + 1}\n0000000000 65535 f \n'
    pdf += ''.join(f'{offset:010d} 00000 n \n' for offset in offsets)
    pdf += f'trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n'
    return pdf.encode('latin-1')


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
        response = self.upload('notes.docx', b'Cell - unit of life')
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

    def test_pdf_file_creates_cards(self):
        pdf = make_pdf(['Lecture 4', 'Enzyme - biological catalyst', 'Q: What speeds up reactions?', 'A: Catalysts'])
        response = self.upload('lecture.pdf', pdf)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.content)
        pairs = list(self.deck.cards.values_list('question', 'answer'))
        self.assertEqual(
            pairs,
            [('Enzyme', 'biological catalyst'), ('What speeds up reactions?', 'Catalysts')],
        )

    def test_invalid_pdf_is_rejected(self):
        response = self.upload('broken.pdf', b'this is not really a pdf')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('file', response.json())
        self.assertEqual(self.deck.cards.count(), 0)

    def test_pdf_without_text_is_rejected(self):
        response = self.upload('scan.pdf', make_pdf([]))
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_rejects_pdfs_that_are_too_large(self):
        pdf = make_pdf(['A - b']) + b'%' * MAX_PDF_SIZE
        response = self.upload('big.pdf', pdf)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('too large', response.json()['file'][0])
