# Security

## What this repository is

Agent folders, desk settings, and three simulated companies (`demo-bank/`, `demo-insurer/`, `demo-retailer/`) that stand in for a company's own systems while an agent is tried. The simulated companies hold simulated data only. They are for a laptop or a development cluster, not for production, and not for real data.

## Reporting a problem

Please do not open a public issue for a security problem. Use **Report a vulnerability** on this repository's Security tab, which reaches the maintainers privately. Say what you found, where, and how to see it. We will answer, and we will say in the fix who reported it unless you ask us not to.

## How the simulated companies are protected

- **One key.** Every data operation, every MCP address and every admin route needs the key, as `X-API-Key` or as a bearer token. It is compared in constant time. Open without a key: the landing page, `/health`, `/healthz`, the docs pages and the OpenAPI documents (and, in the bank, the simulated regulator's publications and feeds).
- **On a cluster the service does not start without a key**, and does not start with the key check switched off. A generated key exists only on a laptop, where it is printed once on the terminal and never sent to the logger. `/health` says whether the key check is on.
- **Events go only where they may.** A subscription is an address the service will call. On a cluster it calls only a public `https` address, or a host you have listed in `<NAME>_WEBHOOK_HOSTS`; it never follows a redirect.
- **The key holder can change and reset the simulated data.** There is one key for reads, changes and `/admin/reset`. Give it only to the platform's tool connections and to the people running the tests.

## What you should do when you deploy one

- Set the key as a secret setting, and use a key of your own.
- The platform needs the app to be reachable without a person's sign-in, so the key is what protects it. On a cluster the internet can reach, the service is reachable from outside with that key: keep it on a development cluster.
- Never put real customer data into a simulated company, and never point an agent at real systems with the simulated company's key.

## Known limits

- No limit on the rate of wrong keys, and no limit on the size of a request.
- The container image and the build actions are pinned by version tag, not by digest.
- The example portals under `banking/apps/` and `retail/apps/` have no sign-in of their own. They are examples to read and adapt, not services to expose.
