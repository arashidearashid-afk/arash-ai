# ARASH CORE — Foundation

This branch is the safe foundation for the ARASH CORE build. It does not replace the live site or claim that generation is available before a provider is configured.

## Product rules
- The owner/admin has no charge inside ARASH AI.
- End users pay for paid generation features using credits or a subscription.
- Chat may remain free; image, music, video and animation can be metered.
- Never trust a role, balance, price, or generation status sent by the browser.
- Provider credentials stay in Cloudflare Worker secrets.
- A generation is marked complete only after the provider confirms completion and returns a usable asset.

## Planned services
1. Identity and role service: verified user identity; admin role resolved server-side.
2. Credit ledger: append-only transactions; reserve credits before paid jobs; refund failed jobs.
3. Generation orchestrator: validates requests, selects a provider, tracks job IDs and status.
4. Provider adapters: music, image, video, speech and animation adapters behind one interface.
5. Asset delivery: store provider output in controlled storage and issue expiring download links.

## Music job contract
Input fields:
- prompt: required, user-authored description
- mode: vocal or instrumental
- voice: female, male, or none
- language: optional language code
- durationSeconds: provider-supported duration
- style: optional genre / mood

A music job must return a job ID and a truthful status such as queued, processing, succeeded, or failed. Do not return a fake audio URL.

## Payment foundation now added
- src/payments.js contains isolated ZarinPal and Zibal request/verification adapters.
- migrations/0001_billing.sql defines users, sessions, wallets, payment orders, credit ledger and generation jobs.
- docs/PAYMENTS_MULTI_GATEWAY.md describes the secure checkout and rollout contract.
- This is not yet a live checkout. No payment endpoint is connected until D1 and trusted user authentication are configured.

## Required Cloudflare resources before live paid use
- D1 database for users, sessions, wallet, orders, ledger and generation jobs.
- Private object storage (R2) for generated audio/video assets.
- Worker secrets for provider API keys.
- Authentication and server-side session validation.
- D1 binding in wrangler.toml using the real database ID.

## Rollout
1. Foundation and request contracts.
2. Secure identity/admin role and D1 ledger.
3. Apply billing migration and connect D1.
4. Secure account registration/login and sessions.
5. Authenticated payment checkout, callbacks and idempotent credit settlement.
6. Music provider adapter and real end-to-end generation.
7. Image/video/animation adapters.
8. Abuse prevention, quotas, monitoring and backups.

## Important
The live main branch is unchanged. The payment adapter and schema are preparatory code only; no real charge can be taken yet. Test provider integrations before enabling live checkout.
