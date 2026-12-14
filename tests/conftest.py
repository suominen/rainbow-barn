import dns.query
import dns.resolver
import pytest


@pytest.fixture(autouse=True)
def no_real_dns(monkeypatch):
    """Fail any test that would send a real DNS query."""

    def refuse(*args, **kwargs):
        raise AssertionError("real DNS in tests")

    monkeypatch.setattr(dns.query, "udp", refuse)
    monkeypatch.setattr(dns.query, "tcp", refuse)
    monkeypatch.setattr(dns.resolver.Resolver, "resolve", refuse)
