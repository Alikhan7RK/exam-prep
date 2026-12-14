from django.db import transaction
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from .models import Card, Deck
from .leitner import due_cards, progress_by_card, record_answer
from .parser import parse_notes
from .quiz import build_quiz
from .serializers import (
    AnswerSerializer,
    CardProgressSerializer,
    CardSerializer,
    DeckSerializer,
    ReviewCardSerializer,
)


DEFAULT_QUIZ_SIZE = 10
MAX_QUIZ_SIZE = 50


class DeckViewSet(viewsets.ModelViewSet):
    serializer_class = DeckSerializer

    def get_queryset(self):
        return Deck.objects.filter(owner=self.request.user).select_related('owner')

    def perform_create(self, serializer):
        serializer.save(owner=self.request.user)

    @action(detail=True, methods=['get'])
    def cards(self, request, pk=None):
        deck = self.get_object()
        serializer = CardSerializer(deck.cards.all(), many=True)
        return Response(serializer.data)

    @action(detail=True, methods=['post'])
    def generate(self, request, pk=None):
        """Create cards in this deck from pasted notes."""
        deck = self.get_object()
        notes = request.data.get('notes', '')
        if not isinstance(notes, str) or not notes.strip():
            return Response(
                {'notes': ['Paste some notes to generate cards from.']},
                status=status.HTTP_400_BAD_REQUEST,
            )

        pairs = parse_notes(notes)
        if not pairs:
            return Response(
                {'notes': [
                    'No cards found. Use lines like "Term - definition", '
                    '"Term: definition" or "Q: ..." followed by "A: ...".'
                ]},
                status=status.HTTP_400_BAD_REQUEST,
            )

        with transaction.atomic():
            cards = Card.objects.bulk_create(
                Card(deck=deck, question=q, answer=a) for q, a in pairs
            )
        return Response(
            {'created': len(cards), 'cards': CardSerializer(cards, many=True).data},
            status=status.HTTP_201_CREATED,
        )

    @action(detail=True, methods=['get'])
    def quiz(self, request, pk=None):
        """Return ?n= random cards as multiple-choice questions."""
        deck = self.get_object()
        try:
            n = int(request.query_params.get('n', DEFAULT_QUIZ_SIZE))
        except ValueError:
            return Response(
                {'n': ['Must be a whole number.']},
                status=status.HTTP_400_BAD_REQUEST,
            )
        n = max(1, min(n, MAX_QUIZ_SIZE))

        cards = deck.cards.all()
        if cards.count() < 2:
            return Response(
                {'detail': 'A quiz needs at least 2 cards in the deck.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return Response({'deck': deck.pk, 'questions': build_quiz(cards, n)})

    @action(detail=True, methods=['get'])
    def review(self, request, pk=None):
        """Cards in this deck that are due for Leitner review today."""
        deck = self.get_object()
        cards = list(due_cards(request.user, deck))
        serializer = ReviewCardSerializer(
            cards, many=True, context={'progress': progress_by_card(request.user, cards)}
        )
        return Response({'deck': deck.pk, 'due_count': len(cards), 'cards': serializer.data})


class CardViewSet(viewsets.ModelViewSet):
    serializer_class = CardSerializer

    def get_queryset(self):
        return Card.objects.filter(deck__owner=self.request.user).select_related('deck')

    @action(detail=True, methods=['post'])
    def answer(self, request, pk=None):
        """Record a review answer: {"correct": true|false}."""
        card = self.get_object()
        serializer = AnswerSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        progress = record_answer(request.user, card, serializer.validated_data['correct'])
        return Response(CardProgressSerializer(progress).data)
