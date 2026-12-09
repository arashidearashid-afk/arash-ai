# ARASH AI — Multi-gateway billing foundation

## Goal
One checkout and one wallet for users, with independent payment adapters. Initial adapters:
- ZarinPal (zarinpal)
- Zibal (zibal)

Adding a provider later must not change wallet, credit-ledger, or generation code.

## Important implementation rules
- This is a foundation, not a live payment rollout. No checkout route is exposed until D1 and trusted user authentication are configured.
- The browser may request a package and choose a gateway, but it must never supply the authoritative user ID, amount, credit amount, role, or payment status.
- The Worker loads the signed-in user and package price from trusted server/database records.
- Create a pending order before calling the gateway. Save the returned authority/track ID.
- On callback, load the pending order from D1 and verify with the same gateway using the stored amount and token. Never trust a browser success flag.
- Credit the wallet and insert one credit_ledger row in a single D1 batch/transaction. The unique credit_ledger.order_id prevents double credit.
- Treat repeat callbacks as idempotent. A verified payment must never create a second credit.
- Amounts in D1 are integer Toman. Both provider adapters convert to Rial for the gateway API. Keep this conversion in one place.
- Provider credentials are Cloudflare Worker secrets only. Never commit them to GitHub or put them in app.js.

## Initial secrets
Set only after creating merchant accounts:
- ZARINPAL_MERCHANT_ID
- ZIBAL_MERCHANT

Do not create fake credentials. A missing provider secret should disable only that provider.

## Cloudflare resources still required
1. Create a D1 database for users, sessions, wallets, payment orders, ledger and generation jobs.
2. Apply migrations/0001_billing.sql.
3. Add the D1 binding to wrangler.toml using the real database ID.
4. Implement secure account registration/login and server-side session validation.
5. Provision provider merchant credentials as Worker secrets.
6. Add authenticated create-payment and callback/verify routes.
7. Test both gateways in their official test/sandbox environments before enabling live checkout.

## Admin billing rule
The admin role must come from the trusted users.role record after validating the session. Do not accept isAdmin, a username, or a balance from the browser. Admin can be exempt from ARASH credits, but provider and infrastructure usage can still cost money.

## Provider references
- ZarinPal v4 SDK and request/verify flow: https://github.com/ZarinPal/ZarinPal-node-SDK
- Zibal API reference: https://help.zibal.ir/
