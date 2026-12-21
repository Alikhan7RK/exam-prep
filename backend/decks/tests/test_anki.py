from pathlib import Path

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import SimpleTestCase
from rest_framework import status
from rest_framework.test import APITestCase

from decks.anki import MAX_APKG_SIZE, html_to_text, read_apkg
from decks.models import Card, Deck

from .apkg import BASIC, CLOZE, apkg

FIXTURE = Path(__file__).parent / 'fixtures' / 'biology.apkg'
User = get_user_model()


def upload(data, name='deck.apkg'):
    return SimpleUploadedFile(name, data, content_type='application/octet-stream')


class HtmlToTextTests(SimpleTestCase):
    def test_tags_entities_and_media(self):
        self.assertEqual(html_to_text('<b>Bold</b> &amp; <i>it</i>'), 'Bold & it')
        self.assertEqual(html_to_text('a<br>b<div>c</div>d'), 'a\nb\nc\nd')
        self.assertEqual(html_to_text('Heart [sound:beat.mp3]<img src="h.png">'), 'Heart')
        self.assertEqual(html_to_text('x&nbsp;&nbsp; y'), 'x y')
        self.assertEqual(html_to_text('<style>p{}</style><script>alert(1)</script>ok'), 'ok')
        self.assertEqual(html_to_text('<div><br></div><div>line</div><br><br>'), 'line')


class ReadApkgTests(SimpleTestCase):
    def test_the_committed_fixture(self):
        with open(FIXTURE, 'rb') as file:
            cards, skipped = read_apkg(upload(file.read()))
        self.assertEqual(
            cards,
            [
                ('Osmosis', 'Water moving across a membrane'),
                ('What does DNA stand for?', 'Deoxyribonucleic acid'),
                ('Mitosis', 'Cell division\ninto two cells'),
            ],
        )
        self.assertEqual(skipped, 2)  # the media-only note and the cloze note

    def test_newer_exports_keep_the_collection_in_anki21(self):
        cards, _ = read_apkg(upload(apkg([(BASIC, ['q', 'a'])], name='collection.anki21')))
        self.assertEqual(cards, [('q', 'a')])

    def test_notes_with_one_field_or_too_long_are_skipped(self):
        long = 'x' * (Card.MAX_QUESTION_LENGTH + 1)
        data = apkg([(BASIC, ['only front']), (BASIC, [long, 'a']), (CLOZE, ['{{c1::x}}', ''])])
        self.assertEqual(read_apkg(upload(data)), ([], 3))

    def test_not_an_apkg(self):
        for data in [b'not a zip', apkg([], name='something-else.db')]:
            with self.assertRaisesMessage(ValueError, 'This is not an Anki .apkg file.'):
                read_apkg(upload(data))

    def test_zstd_collections_from_the_newest_anki(self):
        data = apkg([], name='collection.anki21b')
        with self.assertRaisesMessage(ValueError, 'Support older Anki versions'):
            read_apkg(upload(data))

    def test_broken_database(self):
        import io
        import zipfile

        buffer = io.BytesIO()
        with zipfile.ZipFile(buffer, 'w') as archive:
            archive.writestr('collection.anki2', b'SQLite format 3\x00 but truncated')
        with self.assertRaisesMessage(ValueError, 'Could not read the cards'):
            read_apkg(upload(buffer.getvalue()))

    def test_size_limit(self):
        big = upload(b'0')
        big.size = MAX_APKG_SIZE + 1
        with self.assertRaisesMessage(ValueError, 'too large'):
            read_apkg(big)


class AnkiImportTests(APITestCase):
    url = '/api/decks/import/anki/'

    def setUp(self):
        self.user = User.objects.create_user('alice')
        self.client.force_authenticate(self.user)

    def post(self, data, name='Biology.apkg', **extra):
        return self.client.post(self.url, {'file': upload(data, name), **extra}, format='multipart')

    def test_imports_the_basic_notes(self):
        with open(FIXTURE, 'rb') as file:
            response = self.post(file.read())
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        body = response.json()
        self.assertEqual((body['title'], body['imported'], body['skipped']), ('Biology', 3, 2))
        deck = Deck.objects.get(pk=body['id'], owner=self.user)
        self.assertEqual(
            list(deck.cards.values_list('question', flat=True)),
            ['Osmosis', 'What does DNA stand for?', 'Mitosis'],
        )

    def test_title_can_be_given(self):
        response = self.post(apkg([(BASIC, ['q', 'a'])]), title='  My deck ')
        self.assertEqual(response.json()['title'], 'My deck')

    def test_only_apkg_files(self):
        response = self.post(apkg([(BASIC, ['q', 'a'])]), name='deck.zip')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('.apkg', response.json()['file'][0])

    def test_unreadable_file(self):
        response = self.post(b'garbage')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(response.json()['file'], ['This is not an Anki .apkg file.'])

    def test_errors_in_the_users_language(self):
        response = self.client.post(
            self.url, {'file': upload(b'garbage', 'x.apkg')}, format='multipart',
            HTTP_ACCEPT_LANGUAGE='ru',
        )
        self.assertEqual(response.json()['file'], ['Это не файл Anki .apkg.'])

    def test_no_basic_notes(self):
        response = self.post(apkg([(CLOZE, ['{{c1::x}}', ''])]))
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertFalse(Deck.objects.exists())

    def test_file_is_required_and_login_too(self):
        response = self.client.post(self.url, {}, format='multipart')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.client.force_authenticate(None)
        response = self.post(apkg([(BASIC, ['q', 'a'])]))
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
