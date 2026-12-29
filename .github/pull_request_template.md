## Story

<!-- Public repository: write only "Story: <ID>". Do not link private issues. -->

## What changed

## How each acceptance criterion is proven

| Criterion | Evidence (test name or command) |
| --- | --- |
|  |  |

## Test output

<details><summary>Real output of the suites run</summary>

```
paste here
```

</details>

## Checklist

- [ ] Tests written first, seen failing, now passing
- [ ] No upstream file edited; behaviour added with extend_doctype_class, fields and setup in idempotent Python
- [ ] Every import of CRM or Helpdesk is inside the function that needs it, after an `installed(...)` check
- [ ] `pre-commit run --all-files` passes
- [ ] Commits signed off (`git commit -s`)
