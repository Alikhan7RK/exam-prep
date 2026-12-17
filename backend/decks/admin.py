from django.contrib import admin

from .models import Card, CardProgress, Deck, StudySession, Tag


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


@admin.register(CardProgress)
class CardProgressAdmin(admin.ModelAdmin):
    list_display = ('card', 'user', 'box', 'next_review')
    list_filter = ('box', 'user')


@admin.register(Tag)
class TagAdmin(admin.ModelAdmin):
    list_display = ['name', 'owner']
    list_filter = ['owner']
    search_fields = ['name']


@admin.register(StudySession)
class StudySessionAdmin(admin.ModelAdmin):
    list_display = ['date', 'user', 'cards_reviewed', 'correct']
    list_filter = ['user']
    date_hierarchy = 'date'
