import dns.exception
import dns.message
import dns.name
import dns.rcode
import dns.rdataclass
import dns.rdatatype
import dns.resolver
import pytest

from rainbow_barn import lookup


def message(qname, rcode="NOERROR", answer=()):
    lines = [
        "id 1",
        "opcode QUERY",
        f"rcode {rcode}",
        "flags QR RD RA",
        ";QUESTION",
        f"{qname} IN A",
        ";ANSWER",
        *answer,
        ";AUTHORITY",
        ";ADDITIONAL",
    ]
    return dns.message.from_text("\n".join(lines) + "\n")


class FakeResolver:
    """Stands in for dns.resolver.Resolver with canned zone data.

    `zone` maps an absolute name to one of: "A", "NODATA",
    "CNAME" (alias with a live target), "DANGLING" (alias whose
    target is missing), or an exception instance to raise. Names
    not listed do not exist.
    """

    def __init__(self, search, zone=None, domain=None):
        self.search = [dns.name.from_text(d) for d in search]
        self.domain = dns.name.from_text(domain) if domain else dns.name.root
        self.zone = zone or {}
        self.queries = []

    def resolve(self, qname, rdtype="A", **kwargs):
        assert isinstance(qname, dns.name.Name) and qname.is_absolute()
        assert dns.rdatatype.RdataType.make(rdtype) == dns.rdatatype.A
        assert kwargs == {"search": False, "raise_on_no_answer": False}
        text = qname.to_text()
        self.queries.append(text)
        kind = self.zone.get(text)
        if isinstance(kind, Exception):
            raise kind
        if kind is None:
            msg = message(text, "NXDOMAIN")
        elif kind == "A":
            msg = message(text, answer=[f"{text} 300 IN A 192.0.2.1"])
        elif kind == "NODATA":
            msg = message(text)
        elif kind == "CNAME":
            msg = message(
                text,
                answer=[
                    f"{text} 300 IN CNAME target.elsewhere.example.",
                    "target.elsewhere.example. 300 IN A 192.0.2.2",
                ],
            )
        elif kind == "DANGLING":
            msg = message(
                text,
                "NXDOMAIN",
                answer=[f"{text} 300 IN CNAME gone.elsewhere.example."],
            )
        else:
            raise AssertionError(kind)
        if msg.rcode() == dns.rcode.NXDOMAIN:
            raise dns.resolver.NXDOMAIN(qnames=[qname], responses={qname: msg})
        return dns.resolver.Answer(
            qname, dns.rdatatype.A, dns.rdataclass.IN, msg
        )


SEARCH = ["x.example.", "example.", "other.test."]


def test_free_name_checks_every_search_domain_in_order():
    resolver = FakeResolver(SEARCH)
    assert lookup.find_existing("red-rabbit", resolver) is None
    assert resolver.queries == [
        "red-rabbit.x.example.",
        "red-rabbit.example.",
        "red-rabbit.other.test.",
    ]


def test_bare_name_is_never_queried_as_a_tld():
    resolver = FakeResolver(SEARCH, {"red-rabbit.": "A"})
    assert lookup.find_existing("red-rabbit", resolver) is None
    assert "red-rabbit." not in resolver.queries


def test_existing_name_is_reported_without_trailing_dot():
    resolver = FakeResolver(SEARCH, {"red-rabbit.x.example.": "A"})
    assert lookup.find_existing("red-rabbit", resolver) == "red-rabbit.x.example"


def test_first_matching_domain_wins_and_stops_the_search():
    resolver = FakeResolver(
        SEARCH,
        {"red-rabbit.example.": "A", "red-rabbit.other.test.": "A"},
    )
    assert lookup.find_existing("red-rabbit", resolver) == "red-rabbit.example"
    assert resolver.queries == ["red-rabbit.x.example.", "red-rabbit.example."]


def test_name_without_address_records_still_exists():
    resolver = FakeResolver(SEARCH, {"red-rabbit.example.": "NODATA"})
    assert lookup.find_existing("red-rabbit", resolver) == "red-rabbit.example"


def test_cname_reports_the_alias_not_its_target():
    resolver = FakeResolver(SEARCH, {"red-rabbit.example.": "CNAME"})
    assert lookup.find_existing("red-rabbit", resolver) == "red-rabbit.example"


def test_dangling_cname_still_exists():
    resolver = FakeResolver(SEARCH, {"red-rabbit.x.example.": "DANGLING"})
    assert lookup.find_existing("red-rabbit", resolver) == "red-rabbit.x.example"
    assert resolver.queries == ["red-rabbit.x.example."]


@pytest.mark.parametrize(
    "failure",
    [
        dns.resolver.LifetimeTimeout(timeout=5.0, errors=[]),
        dns.resolver.NoNameservers(),
        dns.exception.Timeout(),
        dns.resolver.YXDOMAIN(),
    ],
)
def test_lookup_failure_is_an_error_never_free(failure):
    resolver = FakeResolver(SEARCH, {"red-rabbit.example.": failure})
    with pytest.raises(lookup.LookupFailed) as excinfo:
        lookup.find_existing("red-rabbit", resolver)
    assert "red-rabbit.example" in str(excinfo.value)


def test_failure_in_a_later_domain_is_not_masked_by_earlier_nxdomain():
    resolver = FakeResolver(
        SEARCH, {"red-rabbit.other.test.": dns.resolver.NoNameservers()}
    )
    with pytest.raises(lookup.LookupFailed):
        lookup.find_existing("red-rabbit", resolver)


def test_falls_back_to_the_resolver_domain_without_a_search_list():
    resolver = FakeResolver([], {"red-rabbit.home.test.": "A"}, "home.test.")
    assert lookup.find_existing("red-rabbit", resolver) == "red-rabbit.home.test"


def test_no_search_list_and_no_domain_is_an_error():
    resolver = FakeResolver([])
    with pytest.raises(lookup.LookupFailed, match="search"):
        lookup.find_existing("red-rabbit", resolver)
    assert resolver.queries == []


def test_missing_resolver_configuration_is_an_error(monkeypatch):
    def broken():
        raise dns.resolver.NoResolverConfiguration("no nameservers")

    monkeypatch.setattr(dns.resolver, "Resolver", broken)
    with pytest.raises(lookup.LookupFailed):
        lookup.find_existing("red-rabbit")


def test_root_in_the_search_list_is_skipped():
    resolver = FakeResolver([".", "example."], {"red-rabbit.": "A"})
    assert lookup.find_existing("red-rabbit", resolver) is None
    assert resolver.queries == ["red-rabbit.example."]


def test_search_list_of_only_root_is_an_error():
    resolver = FakeResolver(["."], {"red-rabbit.": "A"})
    with pytest.raises(lookup.LookupFailed, match="search"):
        lookup.find_existing("red-rabbit", resolver)
    assert resolver.queries == []


def test_malformed_resolver_configuration_is_an_error(monkeypatch):
    def broken():
        raise ValueError("nameserver localhost is not an IP address")

    monkeypatch.setattr(dns.resolver, "Resolver", broken)
    with pytest.raises(lookup.LookupFailed, match="localhost"):
        lookup.find_existing("red-rabbit")
