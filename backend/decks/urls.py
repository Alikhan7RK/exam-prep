from django.urls import path
from rest_framework.routers import DefaultRouter

from .deck_stats import DeckStatsView
from .imports import AnkiImportView, QuizletImportView
from .views import (
    CardViewSet,
    DeckViewSet,
    SharedDeckCopyView,
    SharedDeckView,
    StatsView,
    StudyTimeView,
)

router = DefaultRouter()
router.register('decks', DeckViewSet, basename='deck')
router.register('cards', CardViewSet, basename='card')

urlpatterns = [
    path('stats/', StatsView.as_view(), name='stats'),
    path('stats/time/', StudyTimeView.as_view(), name='study-time'),
    path('decks/import/quizlet/', QuizletImportView.as_view(), name='import-quizlet'),
    path('decks/import/anki/', AnkiImportView.as_view(), name='import-anki'),
    path('decks/<int:pk>/stats/', DeckStatsView.as_view(), name='deck-stats'),
    path('shared/<str:slug>/', SharedDeckView.as_view(), name='shared-deck'),
    path('shared/<str:slug>/copy/', SharedDeckCopyView.as_view(), name='shared-deck-copy'),
    *router.urls,
]
