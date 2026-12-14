---
status: accepted
date: 2026-12-14
---

# Decide name availability with our own DNS queries over the search list

## Context and problem statement

A generated hostname must not be offered when it already exists in
DNS, and an existing name must be reported as the FQDN it was found
under, without following CNAMEs. The short name has to be tried
against the search list configured on the host. How is the lookup
done, and what counts as "exists"?

## Considered options

- The C library resolver, through `socket.getaddrinfo`.
- dnspython with its built-in search-list handling
  (`resolve(name, search=True)`).
- dnspython, building the search-list candidates ourselves and
  querying each one as an absolute name.

## Decision outcome

Chosen option: "dnspython, building the candidates ourselves",
because it is the only one under which every rule below holds: the
other two either lose the alias name or query names we do not want
queried.

The rules:

- Candidates are `name.<domain>` for each search-list domain, in
  resolver order. The root domain is skipped if the search list
  names it. Without a search list, the resolver's own domain is
  used; with neither, the check fails.
- The bare name is never queried as a top-level name.
- Each candidate is queried for an A record. The name **exists**
  unless the answer is NXDOMAIN. An empty NOERROR answer counts as
  existing: the name carries other record types, or has names below
  it.
- An NXDOMAIN answer that carries a CNAME for the queried name means
  the alias exists and its target does not. The alias counts as
  existing.
- The first candidate that exists ends the search, and that
  candidate, not a CNAME target, is the FQDN reported.
- Any other outcome (timeout, SERVFAIL, no usable resolver
  configuration) is an error. It is never read as "the name is
  free".

### Consequences

- Good, because a name is refused if it is in use in any searched
  domain, so a short name stays unambiguous across them.
- Good, because a DNS outage cannot hand out a name that is in use.
- Bad, because `/etc/hosts` and other name services are not
  consulted; a name that exists only there is offered.
- Bad, because a wildcard record in a search domain makes every name
  exist. The command then gives up at its retry limit and says so.
- Bad, because dnspython is a dependency outside the standard
  library.

## Pros and cons of the options

### C library resolver

- Good, because it needs no dependency and behaves like every other
  program on the host.
- Bad, because it also answers from `/etc/hosts`.
- Bad, because it reports only the canonical name. For an alias
  that is the CNAME target, so the alias's own FQDN, and the search
  domain it was found in, are lost.
- Bad, because telling a name without address records from a name
  that does not exist depends on the platform's error codes.

### dnspython with built-in search handling

- Good, because the search list and `ndots` are applied for us,
  and the answer carries the candidate name that matched.
- Bad, because it also tries the bare name as a top-level name.
- Bad, because an alias with a missing target is treated as
  NXDOMAIN and the search moves on.

### dnspython, own candidates

- Good, because every rule above is explicit in the code and covered
  by a test.
- Bad, because `ndots` and other resolver options are not honoured;
  that is acceptable for generated single-label names.
