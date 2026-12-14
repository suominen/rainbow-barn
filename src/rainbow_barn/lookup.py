"""Check whether a short hostname already exists in DNS.

See docs/adr/0001-dns-existence-check.md for why the check is done
this way.
"""

import dns.exception
import dns.name
import dns.resolver


class LookupFailed(Exception):
    """DNS could not say whether a name exists."""


def _search_domains(resolver):
    # The root is left out: with it, the bare name would be queried
    # as a top-level name.
    domains = [d for d in resolver.search if d != dns.name.root]
    if domains:
        return domains
    if resolver.domain is not None and resolver.domain != dns.name.root:
        return [resolver.domain]
    raise LookupFailed("the resolver has no search list or domain configured")


def _exists(resolver, qname):
    try:
        resolver.resolve(qname, "A", search=False, raise_on_no_answer=False)
    except dns.resolver.NXDOMAIN as exc:
        # The alias itself exists when a CNAME was followed to a
        # target that does not.
        return exc.canonical_name != qname
    except dns.exception.DNSException as exc:
        detail = str(exc) or type(exc).__name__
        raise LookupFailed(
            f"lookup of {qname.to_text(omit_final_dot=True)} failed: {detail}"
        ) from exc
    return True


def find_existing(name, resolver=None):
    """Return the FQDN under which `name` exists, or None if it is free.

    The search list is walked in resolver order and the first domain
    in which the name exists wins. The FQDN is the name queried, not
    the target of any CNAME, and has no trailing dot.
    """
    if resolver is None:
        try:
            resolver = dns.resolver.Resolver()
        except (dns.exception.DNSException, ValueError) as exc:
            # dnspython raises a plain ValueError for a nameserver
            # entry it cannot parse.
            detail = str(exc) or type(exc).__name__
            raise LookupFailed(f"no usable resolver configuration: {detail}") from exc
    label = dns.name.from_text(name, origin=None)
    for domain in _search_domains(resolver):
        qname = label.concatenate(domain)
        if _exists(resolver, qname):
            return qname.to_text(omit_final_dot=True)
    return None
