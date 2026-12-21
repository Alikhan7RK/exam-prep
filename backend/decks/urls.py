from django.urls import path
from rest_framework.routers import DefaultRouter

from .imports import QuizletImportView
from .views import CardViewSet, DeckViewSet, SharedDeckCopyView, SharedDeckView, StatsView

router = DefaultRouter()
router.register('decks', DeckViewSet, basename='deck')
router.register('cards', CardViewSet, basename='card')

urlpatterns = [
    path('stats/', StatsView.as_view(), name='stats'),
    path('decks/import/quizlet/', QuizletImportView.as_view(), name='import-quizlet'),
    path('shared/<str:slug>/', SharedDeckView.as_view(), name='shared-deck'),
    path('shared/<str:slug>/copy/', SharedDeckCopyView.as_view(), name='shared-deck-copy'),
    *router.urls,
]
