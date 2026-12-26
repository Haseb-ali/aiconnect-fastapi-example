# API and webhooks

## Create an API key

An admin creates keys in **Settings > API**. A key shows once, so store it safely. Send it in the `Authorization: Bearer` header.

## Rate limits

The Team plan allows 120 requests a minute and the Business plan 600. Past the limit, the API answers 429 with a `Retry-After` header.

## Webhooks

Add an address in **Settings > Webhooks** to hear about `ticket.created`, `ticket.updated` and `ticket.closed`. Each delivery is signed in the `X-Acme-Signature` header. A failed delivery is sent again up to 5 times over 24 hours.
