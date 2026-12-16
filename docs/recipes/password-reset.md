# Send a password reset

Like the [receipt recipe](receipt-with-pdf.md), minus the attachment. Use `fallback` if most of your users are subscribers and you still want their name available when they are:

``` python
import listmonk

RESET_TEMPLATE = 3


def send_password_reset(email: str, reset_url: str) -> bool:
    return listmonk.send_transactional_email(
        email,
        RESET_TEMPLATE,
        subscriber_mode='fallback',
        template_data={'reset_url': reset_url},
        content_type='html',
    )
```

Remember that in `fallback` mode the subscriber fields other than the email are empty when the lookup fails, so write the template to work with `{{ .Tx.Data.reset_url }}` and a generic greeting.

Like every recipe, this assumes your app [connected to Listmonk at startup](../user-guide/web-apps.md#give-listmonk-one-home-in-your-app). In async code, await the `_async` twin of each call; see [Async](../user-guide/async.md).
