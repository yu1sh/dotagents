---
name: find-docs
description: Verify version-specific APIs, configuration, or migrations in external developer docs. Use Context7 when it covers the library.
---

# Documentation lookup

Identify the relevant version from the request or the repository's dependencies. Use Context7 for the library or SDK when it covers that version. Resolve the library ID first unless the user supplied one.

```sh
npx ctx7@latest library "<library>" "<question>"
npx ctx7@latest docs "<library-id>" "<question>"
```

Use an installed `ctx7` command if available. Prefer the exact version from the results, and keep sensitive data and proprietary code out of both queries. Include the API or behavior being verified in the query.

If Context7 lacks coverage, returns a quota error, or cannot establish the version-specific answer, use the official versioned documentation or upstream source. Identify any version mismatch that affects the answer.
