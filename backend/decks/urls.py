from rest_framework.routers import DefaultRouter

from .views import CardViewSet, DeckViewSet

router = DefaultRouter()
router.register('decks', DeckViewSet)
router.register('cards', CardViewSet)

urlpatterns = router.urls
