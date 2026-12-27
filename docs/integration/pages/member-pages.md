# Member pages that had no template (design F)

Four handlers in `core/routes_premium_api.py` and `core/routes_auth.py` render templates that were never made, so they
answer 500 on the site today. With design F on they work; the handlers are unchanged. With the flag off they still fail.

| Address | When a member sees it | Now |
|---|---|---|
| `/subscribe/terminal/success` | straight after a card payment for the API plan; this page hands over the API key | key with a copy button; a plain sentence when the key is not ready or Stripe does not answer |
| `/terminal/account` | a Commander's account | plan, API key if there is one, links to the member tools |
| `/terminal/dashboard` | API usage | the same page as `/api/dashboard` |
| `/terminal/playground` | try the API | the same page as `/api/playground` |

For the owner: anyone who paid through the first address while the site had no page for it got an error instead of the key.
The payment service sends the key by email as well, if mail was working. There is one key in the database, the demo key.

## Two pages behind links in emails

| Address | On the site today | Now |
|---|---|---|
| `/unsubscribe?token=…` | the old red and black page | the new design; the handler that ends the subscription is unchanged. The emails of March 2026 used `/newsletter/unsubscribe`, which answered 404: it now leads here with its token |
| `/account/set-password?token=…` | the old red and black page | the new design; the handler, its rules and its form fields are unchanged |

`/unsubscribe` acts as soon as it is opened, as before. Mail scanners that open links can therefore end a subscription.
