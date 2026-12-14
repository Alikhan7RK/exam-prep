from django.contrib import admin

from .models import Card, Deck


class CardInline(admin.TabularInline):
    model = Card
    extra = 1


@admin.register(Deck)
class DeckAdmin(admin.ModelAdmin):
    list_display = ('title', 'owner', 'created_at')
    list_filter = ('owner',)
    search_fields = ('title', 'description')
    inlines = [CardInline]


@admin.register(Card)
class CardAdmin(admin.ModelAdmin):
    list_display = ('question', 'deck')
    list_filter = ('deck',)
    search_fields = ('question', 'answer')
