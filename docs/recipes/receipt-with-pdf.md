# Send a receipt with a PDF

Receipts go to whoever paid, subscriber or not, so use external mode and carry everything the template needs in `template_data`.

``` python
from pathlib import Path

import listmonk

RECEIPT_TEMPLATE = 4  # a 'tx' template


def send_receipt(email: str, order_id: int, total: str, pdf_path: Path) -> bool:
    return listmonk.send_transactional_email(
        email,
        RECEIPT_TEMPLATE,
        subscriber_mode='external',
        template_data={'order_id': order_id, 'total': total},
        attachments=[pdf_path],
        content_type='html',
        altbody=f'Thanks for order {order_id}. Your receipt is attached.',
    )
```

In external mode only `{{ .Subscriber.Email }}` is available, so the template reads the order number as `{{ .Tx.Data.order_id }}`. See [Transactional email](../user-guide/transactional-email.md#people-who-are-not-subscribers).

Like every recipe, this assumes your app [connected to Listmonk at startup](../user-guide/web-apps.md#give-listmonk-one-home-in-your-app). In async code, await the `_async` twin of each call; see [Async](../user-guide/async.md).
