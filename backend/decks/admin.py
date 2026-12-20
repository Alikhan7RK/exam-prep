from django.contrib import admin

from .models import Card, CardProgress, Deck, StarredCard, StudySession, Tag


class CardInline(admin.TabularInline):
    model = Card
    extra = 1


@admin.register(Deck)
class DeckAdmin(admin.ModelAdmin):
    list_display = ('title', 'owner', 'is_public', 'created_at')
    list_filter = ('is_public', 'owner')
    readonly_fields = ('share_slug',)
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


@admin.register(StarredCard)
class StarredCardAdmin(admin.ModelAdmin):
    list_display = ('card', 'user', 'created_at')
    list_select_related = ('card', 'user')
