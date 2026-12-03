"""Tests for the health check and the Prometheus metrics endpoint (qaldyk/monitoring.py)."""

import logging
import subprocess
import sys
from unittest import mock

from django.conf import settings
from django.db.utils import OperationalError
from django.test import TestCase

from .models import Container, ResidentRequest


class HealthzTests(TestCase):
    def test_reports_ok_when_the_database_answers(self):
        response = self.client.get("/healthz/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "ok")
        self.assertEqual(response.json()["database"], "ok")

    def test_reports_503_when_the_database_is_down(self):
        with mock.patch("qaldyk.monitoring.connection.cursor", side_effect=OperationalError):
            response = self.client.get("/healthz/")

        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json()["database"], "unavailable")

    def test_is_never_cached(self):
        response = self.client.get("/healthz/")

        self.assertIn("no-cache", response["Cache-Control"])


class MetricsTests(TestCase):
    def metrics(self, **headers):
        return self.client.get("/metrics", REMOTE_ADDR="172.18.0.5", **headers)

    def test_served_inside_the_docker_network(self):
        response = self.metrics()

        self.assertEqual(response.status_code, 200)
        self.assertIn("text/plain", response["Content-Type"])
        self.assertIn(b"qaldyk_http_requests_total", response.content)

    def test_hidden_from_requests_through_the_tunnel(self):
        response = self.metrics(HTTP_CF_CONNECTING_IP="203.0.113.7")

        self.assertEqual(response.status_code, 404)

    def test_hidden_from_public_addresses(self):
        # A real public address: Python treats the documentation ranges as private
        response = self.client.get("/metrics", REMOTE_ADDR="8.8.8.8")

        self.assertEqual(response.status_code, 404)

    def test_counts_requests_by_route_not_by_raw_path(self):
        self.client.get("/login/")
        self.client.get("/c/999999/")

        body = self.metrics().content.decode()

        self.assertIn('route="/login/"', body)
        self.assertIn('route="/c/<int:pk>/"', body)
        # Тек белгілерді тексереміз: сандық мәндерде (мысалы,
        # process_cpu_seconds_total 1.3599999999999999) бұл цифрлар кездейсоқ болуы мүмкін.
        self.assertNotRegex(body, r'route="[^"]*999999')

    def test_unknown_urls_share_one_label(self):
        self.client.get("/no-such-page-12345/")

        body = self.metrics().content.decode()

        self.assertIn('route="<unmatched>",status="404"', body)
        self.assertNotIn("no-such-page-12345", body)

    def test_measures_response_time(self):
        self.client.get("/login/")

        body = self.metrics().content.decode()

        self.assertIn('qaldyk_http_request_duration_seconds_bucket{le="0.01",method="GET",route="/login/"}', body)

    def test_metrics_and_static_requests_are_not_counted(self):
        self.metrics()
        self.client.get("/static/sensor/css/dashboard.css")

        body = self.metrics().content.decode()

        self.assertNotIn('route="/metrics"', body)
        self.assertNotIn("/static/", body)

    def test_exports_business_counts(self):
        Container.objects.create(name="Test", location="Абай даңғылы, 1")
        ResidentRequest.objects.create(category="overflow", address="Абай даңғылы, 1")

        body = self.metrics().content.decode()

        self.assertIn("qaldyk_containers 1.0", body)
        self.assertIn('qaldyk_resident_requests{status="new"} 1.0', body)
        self.assertIn('qaldyk_resident_requests{status="done"} 0.0', body)


class ProbeLogFilterTests(TestCase):
    def record(self, message, level=logging.INFO, name="django.server"):
        return logging.LogRecord(name, level, __file__, 1, message, None, None)

    def keeps(self, record):
        from qaldyk.log_filters import SkipProbeRequests

        return SkipProbeRequests().filter(record)

    def test_drops_successful_probe_requests(self):
        self.assertFalse(self.keeps(self.record('"GET /metrics HTTP/1.1" 200 7437')))
        self.assertFalse(self.keeps(self.record('"GET /healthz/ HTTP/1.1" 200 64')))

    def test_keeps_failed_probe_requests(self):
        self.assertTrue(self.keeps(self.record('"GET /healthz/ HTTP/1.1" 503 61', logging.ERROR)))

    def test_loads_before_django_is_ready(self):
        # settings.LOGGING imports the filter while Django is still starting; pulling
        # in models from there once crashed the server on start-up
        code = "import sys, qaldyk.log_filters; sys.exit('django' in sys.modules)"
        result = subprocess.run([sys.executable, "-c", code], cwd=settings.BASE_DIR)

        self.assertEqual(result.returncode, 0)

    def test_keeps_other_requests_and_loggers(self):
        self.assertTrue(self.keeps(self.record('"GET /login/ HTTP/1.1" 200 13435')))
        self.assertTrue(self.keeps(self.record('GET /metrics failed', name="sensor.views")))
