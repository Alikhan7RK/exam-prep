from rest_framework import serializers

from .models import Card, Deck


class CardSerializer(serializers.ModelSerializer):
    class Meta:
        model = Card
        fields = ['id', 'deck', 'question', 'answer']

    def get_fields(self):
        fields = super().get_fields()
        # Cards can only be added to the requesting user's own decks.
        request = self.context.get('request')
        if request is not None and 'deck' in fields and not fields['deck'].read_only:
            fields['deck'].queryset = Deck.objects.filter(owner=request.user)
        return fields


class DeckSerializer(serializers.ModelSerializer):
    owner = serializers.ReadOnlyField(source='owner.username')
    card_count = serializers.IntegerField(source='cards.count', read_only=True)

    class Meta:
        model = Deck
        fields = ['id', 'title', 'description', 'owner', 'created_at', 'card_count']
        read_only_fields = ['created_at']
