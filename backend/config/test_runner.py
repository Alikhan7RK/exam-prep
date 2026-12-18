import logging

from django.test.runner import DiscoverRunner


class QuietTestRunner(DiscoverRunner):
    """The test suite makes many deliberate 4xx requests; don't log a warning for each."""

    def setup_test_environment(self, **kwargs):
        super().setup_test_environment(**kwargs)
        logging.getLogger('django.request').setLevel(logging.ERROR)
