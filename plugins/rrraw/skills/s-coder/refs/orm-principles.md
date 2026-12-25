# ORM Principles (JPA / Hibernate)

Principles for JPA entity design, fetch strategies, and transaction boundaries. Complements `java.spring.md` and `code.principles.md`.

## Fetch Strategy

### EAGER for Everything That Is Used

| Association | Fetch |
|-------------|-------|
| Will be used, single or list | **EAGER** |
| Optional single field (not a list) that callers often do not need | LAZY is allowed |
| List or other collection | **Never LAZY**: reading it per parent is N+1, and the larger the list, the worse. A large list that callers do not need stays out of the entity; query it with `Pageable` |

Set `fetch` explicitly: JPA defaults `@OneToMany` and `@ManyToMany` to LAZY.

**EAGER alone does not prevent N+1 in JPQL and derived queries.** Hibernate runs the query, then loads each eager association with extra selects. Fetch it in the query (`JOIN FETCH`, `@EntityGraph`), or put `@Fetch(FetchMode.SUBSELECT)` on the collection, which loads it for all parents in one extra query. In a paged query use `@BatchSize` on the collection instead: with `JOIN FETCH` on a collection, Hibernate reads all rows and pages in memory.

### Caller-Controlled Fetch

For the optional fields that stay LAZY, prefer one repository method that accepts an `EntityGraph` or fetch-spec parameter — the caller decides what to load on top of the eager fields. Avoid multiple `findById`, `findByIdWithCoupon`, `findByIdWithCouponAndInvoice` variants. Pass the graph as a load graph (`jakarta.persistence.loadgraph`): a fetch graph treats every attribute that it does not name as LAZY.

### Transaction Boundaries

- Use `@Transactional(transactionManager = "...", readOnly = true)` on service methods that read entities and traverse associations. Ensures the session stays open for lazy loads if present.
- With multiple datasources, always specify `transactionManager` explicitly — never rely on default.

## Query Performance

- **Unbounded queries**: Never use `findAll()` for list endpoints — use `Pageable` or `LIMIT`. Even for lookup tables assumed small, add an explicit limit (e.g. 100–200) so unexpected volume growth won't break the service.
- **Cartesian products**: `JOIN FETCH` at most one collection per query. Multiple collections in one query multiply rows (order × items × products). Load the others with `@Fetch(FetchMode.SUBSELECT)` or separate queries.
- **Count queries**: Use `repository.count()` or `SELECT COUNT(...)` — never load entities just to get `.size()`.
- **Open Session in View**: Set `spring.jpa.open-in-view=false`. Default `true` masks N+1 in controllers and couples view layer to persistence.

## Batch Operations

- Use `saveAll(entities)` with `spring.jpa.properties.hibernate.jdbc.batch_size` (e.g. 50) — never `save()` inside a loop.
- For bulk updates: use `@Modifying` JPQL (`UPDATE Entity SET ... WHERE ...`) — never load-then-save in a loop.

## Security

- **Native queries**: Always use `:param` named parameters in `@Query(nativeQuery=true)` — never string concatenation (SQL injection).
- **Entity exposure**: Never return JPA entities from controllers — map to DTOs at API boundary. Entities leak internal fields, lazy proxies, and enable mass assignment.
- **toString()**: Exclude sensitive fields (passwords, tokens, PII) from entity `toString()` — they end up in logs.
- **Cascade delete**: Use `CascadeType.REMOVE` / `orphanRemoval=true` only within the same aggregate root — never across trust boundaries.

## Prefer / Avoid

| Prefer | Avoid |
|--------|-------|
| EAGER for every association that is used | LAZY on anything but an optional single field |
| `JOIN FETCH`, `@EntityGraph` or `FetchMode.SUBSELECT` in queries | N+1 from lazy collections, or from EAGER without a fetch in the query |
| One method with `EntityGraph` parameter — caller controls fetch | Multiple `findByIdWithX`, `findByIdWithY` variants |
| `@Transactional(readOnly = true)` on read methods | Accessing lazy associations outside transaction |
| Projections / DTOs for list/display queries | Loading full entity graphs for display |
| `Pageable` or `LIMIT` for list queries | `findAll()` on unbounded tables |
| `saveAll()` + `batch_size` for bulk inserts | `save()` inside loops |
| `@Modifying` JPQL for bulk updates | Load-then-save in loops |
| `repository.count()` or `SELECT COUNT(...)` | Loading entities to get `.size()` |
| `spring.jpa.open-in-view=false` | Default OSIV (masks N+1 in controllers) |
| Minimum cascade needed | `CascadeType.ALL` on every relationship |
| DTOs at API boundary | Returning JPA entities from controllers |
| Named params `:param` in native queries | String concatenation in `@Query` |

## Common Mistakes

**BUG**: LAZY association on `User.roles` — every auth call needs roles, so it's used 100% of the time.

**FIX**: Use EAGER.

**BUG**: No `@Transactional` on service method that reads an optional LAZY field (`user.getAvatar()`) — `LazyInitializationException` when session closes.

**FIX**: Add `@Transactional(transactionManager = "appTransactionManager", readOnly = true)` to the service method.

**BUG**: `repository.save(entity)` inside a loop for 1000 records — 1000 round-trips, slow and resource-heavy.

**FIX**: Collect entities in a list, call `repository.saveAll(list)`, and set `hibernate.jdbc.batch_size=50`.

**BUG**: `SELECT o FROM Order o JOIN FETCH o.items JOIN FETCH o.shipments` — cartesian product (orders × items × shipments rows).

**FIX**: Fetch at most one collection per query. Load the second one with `@Fetch(FetchMode.SUBSELECT)` or a separate query.

**BUG**: `@Query("SELECT * FROM users WHERE name = '" + name + "'", nativeQuery = true)` — SQL injection.

**FIX**: Use `@Query("SELECT * FROM users WHERE name = :name", nativeQuery = true)` with `@Param("name")`.
