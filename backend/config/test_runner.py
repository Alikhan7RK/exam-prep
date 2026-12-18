import logging

from django.test.runner import DiscoverRunner


class QuietTestRunner(DiscoverRunner):
    """Keep the test output free of log messages the tests cause on purpose."""

    def setup_test_environment(self, **kwargs):
        super().setup_test_environment(**kwargs)
        self.quiet_expected_logs()

    @staticmethod
    def quiet_expected_logs():
        # Many deliberate 4xx requests, and PDF uploads that are not really PDFs.
        logging.getLogger('django.request').setLevel(logging.ERROR)
        logging.getLogger('pypdf').setLevel(logging.ERROR)
