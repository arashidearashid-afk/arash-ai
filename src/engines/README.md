# ARASH Engine Registry

This is an isolated backend foundation. It does not modify the site UI, page images, CSS, or gallery assets.

- `src/engines/registry.js` lists current engine maturity and validates provider-neutral generation job requests.
- A job returned with `queued-for-provider` is only a validated request object. It is not persisted, dispatched, rendered, or billed.
- `execution.submitted` remains false until a real worker/provider adapter is implemented and verified.
- Current maturity labels deliberately distinguish planners/libraries from actual media generators.

Run tests with Node.js 20+: `npm test`.
