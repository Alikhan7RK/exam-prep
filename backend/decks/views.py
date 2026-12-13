from django.db import transaction
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from .models import Card, Deck
from .parser import parse_notes
from .serializers import CardSerializer, DeckSerializer


class DeckViewSet(viewsets.ModelViewSet):
    queryset = Deck.objects.all()
    serializer_class = DeckSerializer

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


class CardViewSet(viewsets.ModelViewSet):
    queryset = Card.objects.select_related('deck')
    serializer_class = CardSerializer
