from django.urls import path
from rest_framework.routers import DefaultRouter

from .views import CardViewSet, DeckViewSet, SharedDeckView, StatsView

router = DefaultRouter()
router.register('decks', DeckViewSet, basename='deck')
router.register('cards', CardViewSet, basename='card')

urlpatterns = [
    path('stats/', StatsView.as_view(), name='stats'),
    path('shared/<str:slug>/', SharedDeckView.as_view(), name='shared-deck'),
    *router.urls,
]
