# Email setup

Use your own support address, such as help@yourcompany.example, with Acme Desk.

## Forward your support address

In your email provider, forward the support address to the inbox address shown in **Settings > Inboxes**. Acme Desk sends a confirmation code as a ticket. Paste it in your provider to finish.

## Verify your domain

Add the two DKIM records and the SPF record from **Settings > Domains** to your DNS. Verification usually takes under an hour and can take up to 48 hours. Until it is done, replies go out from an acmedesk.example address.

## Emails are not arriving

Check that forwarding is still on, then look in **Tickets > Spam**. If a sender was marked as spam by mistake, open the ticket and choose **Not spam**.
