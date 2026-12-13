# Protect an Express sign-in flow

Compare shadow and enforced decisions for two independent browser sessions. The [sample application](app.js) uses a deterministic identity provider fixture and an in-memory session store. No password, external provider, model download or account is required.

## Run the walkthrough

Use Git, Node 22.13+, npm and Python 3.11+ for the source checkout helper. From the [examples repository](../../README.md), run

```sh
python3 scripts/fetch_sdk.py
npm ci --ignore-scripts
npm run sessions
```

[The harness](demo.js) starts a temporary Express server on an available loopback port and exercises it with generated session cookies. It checks that successful sign-in rotates the cookie and that the previous cookie no longer grants access. The server closes automatically.

| Step | Shadow | Enforce |
| --- | --- | --- |
| Identity provider declines the first sign-in | 401 | 401 |
| Same session attempts a sign-in that would succeed | 204 | 429 |
| Separate session completes sign-in | 204 | 204 |
| Separate session uses the dashboard | 200 | 200 |

The second sign-in illustrates a **false positive**. A teaching score marks activity after a previous failure as suspicious. In shadow mode it records the proposed decision, and the authorized user can finish. Enforcement interrupts the user before the identity provider sees this request. Compare both outcomes and choose realistic limits before activating a model.

## Integrate the pattern

- Verify the session in middleware before `protect`. Use a stable internal principal for counting. Keep session cookies and sign-in data out of model inputs. The scoring example uses only the count of earlier failures.
- Restrict the live check to `/signin`. The dashboard continues to enforce its own session authorization. The base two-failure rule remains independent of the model.
- Inspect the guard events and the local reviewer’s `decisions`. The harness checks the score’s labels and verifies that events omit generated cookie values.
- Replace the fixture with a production identity provider and an expiring session store. Keep cookie rotation, HTTPS, CSRF defenses and session invalidation. Never expose the fixture as a public login service.

The harness explicitly transports cookies on loopback. Browsers should use secure cookies over HTTPS. Run `node --test tests/sessions.test.js` for the two sign-in checks. For a long-running basic example, see [Express](../../node/express/README.md).
