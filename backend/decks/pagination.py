from rest_framework.pagination import PageNumberPagination


class DeckPagination(PageNumberPagination):
    """Pages of decks: ``?page=2``, optionally ``?page_size=50`` (at most 100)."""

    page_size = 20
    page_size_query_param = 'page_size'
    max_page_size = 100
