from rest_framework import serializers

from .models import Card, Deck


class CardSerializer(serializers.ModelSerializer):
    class Meta:
        model = Card
        fields = ['id', 'deck', 'question', 'answer']


class DeckSerializer(serializers.ModelSerializer):
    card_count = serializers.IntegerField(source='cards.count', read_only=True)

    class Meta:
        model = Deck
        fields = ['id', 'title', 'description', 'created_at', 'card_count']
        read_only_fields = ['created_at']
