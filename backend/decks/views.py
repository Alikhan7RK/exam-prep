from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from .models import Card, Deck
from .serializers import CardSerializer, DeckSerializer


class DeckViewSet(viewsets.ModelViewSet):
    queryset = Deck.objects.all()
    serializer_class = DeckSerializer

    @action(detail=True, methods=['get'])
    def cards(self, request, pk=None):
        deck = self.get_object()
        serializer = CardSerializer(deck.cards.all(), many=True)
        return Response(serializer.data)


class CardViewSet(viewsets.ModelViewSet):
    queryset = Card.objects.select_related('deck')
    serializer_class = CardSerializer
