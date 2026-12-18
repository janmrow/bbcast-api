---
name: just-enough
description: Reassess whether a backend design, dependency, abstraction or operational mechanism is justified. Use when a change adds caching, concurrency, extra processes, storage, infrastructure or other complexity that may exceed the risk it addresses.
---

# Just Enough for BBcast API

Use this as a short decision aid, not a required ritual or approval gate. Complexity must earn its place by addressing a current risk or value; it is not free.

## Ask these questions

1. **What risk warrants the addition?** Name the concrete failure, load, constraint or product need. "May be useful later" is not evidence.
2. **What is the smallest adequate design?** Consider doing less: one process with a bounded snapshot or in-memory cache versus a shared cache or extra workers when traffic actually multiplies; an explicit stale fallback versus a background refresh scheme; a local function versus a new service or dependency.
3. **How does it fail?** Think about expiry, clock skew, concurrent misses, partial provider responses, restart, cold start and upstream failure. State what stale data, missing data and errors mean to the caller.
4. **How can we prove it works?** Pick the lowest test level that distinguishes the risk: a pure expiry test with controllable time, a controlled HTTP provider response, an in-process ASGI contract test, or a bounded concurrent-miss test with synchronization instead of sleeps. Check that a plausible fault fails for the intended reason.
5. **What evidence would justify revisiting it?** Record the observed limit, measurement or requirement that would make the more complex design worthwhile.

## Keep what earns it

Do not simplify away a real correctness, safety, privacy or operability requirement. Do not add shared caches, queues, persistence, extra processes or infrastructure without a demonstrated need. Stop when further refinement costs more than the risk it reduces.
