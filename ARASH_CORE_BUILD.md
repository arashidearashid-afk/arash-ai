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
- mode: `vocal` or `instrumental`
- voice: `female`, `male`, or `none`
- language: optional language code
- durationSeconds: provider-supported duration
- style: optional genre / mood

A music job must return a job ID and a truthful status such as `queued`, `processing`, `succeeded`, or `failed`. Do not return a fake audio URL.

## Required Cloudflare resources before live paid use
- Durable database (D1) for users, credit ledger and generation jobs.
- Private object storage (R2) for generated audio/video assets.
- Worker secrets for provider API keys and payment webhook verification.
- Authentication and payment provider selected for the target market.

## Rollout
1. Foundation and request contracts.
2. Secure identity/admin role and D1 ledger.
3. Music provider adapter and real end-to-end generation.
4. Payment checkout/webhook and credit settlement.
5. Image/video/animation adapters.
6. Abuse prevention, quotas, monitoring and backups.

## Important
No payment integration or music provider is enabled by this foundation commit. Those require a selected provider, its current API contract, and verified pricing/terms. The live `main` branch is unchanged until the work is reviewed and merged.
