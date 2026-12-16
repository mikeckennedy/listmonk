![listmonk: the Python client for Listmonk](assets/listmonk-banner.png)

![listmonk: The Python client for Listmonk](https://mkennedy-shared.nyc3.digitaloceanspaces.com/github/listmonk-banner.png)

## Listmonk Email API Client for Python

Somewhere in your app, a person just clicked "Sign up". A welcome email has to leave the building, a newsletter needs them on the right list, and next Tuesday they will forget their password. [Listmonk](https://listmonk.app) is the open source, self-hosted mail platform that handles all of that. This package is how your Python code talks to it.

`listmonk` is built on [httpx2](https://github.com/pydantic/httpx2) and [pydantic](https://pydantic.dev) and is meant for wiring a Listmonk instance into your web app. The [Listmonk API is extensive](https://listmonk.app/docs/apis/apis/); this client deliberately covers the subset most apps need day to day: subscribe, unsubscribe, segment people into lists, send the one-off emails your app depends on, and run campaigns.

``` python
import listmonk

listmonk.set_url_base('https://listmonk.your.domain')
if not listmonk.login('api_user', 'token-from-listmonk'):
    raise SystemExit('Listmonk rejected the credentials or is unreachable.')

# Jane signs up for the newsletter...
jane = listmonk.create_subscriber('jane@example.com', 'Jane Doe', list_ids={7}, pre_confirm=True)

# ...forgets her password a week later...
listmonk.send_transactional_email('jane@example.com', template_id=3, template_data={'reset_code': 'abc123'})

# ...and one day clicks unsubscribe.
listmonk.block_subscriber(jane)
```

🔀 Writing async code? Every call that talks to Listmonk has an awaitable twin with an `_async` suffix, taking the same arguments and returning the same models. One login serves both.

``` python
jane = await listmonk.subscriber_by_email_async('jane@example.com')
await listmonk.block_subscriber_async(jane)
```

The [async guide](https://mkennedy.codes/docs/listmonk/user-guide/async.html) covers FastAPI and friends, running calls side by side, and testing, and there's a [complete FastAPI signup example](https://mkennedy.codes/docs/listmonk/recipes/signup-form-async.html).

### Installation

``` bash
pip install listmonk    # or: uv add listmonk
```

It needs Python 3.10 or newer. You need two things from your Listmonk instance: its address, and an API user. Recent Listmonk versions want you to create a dedicated API user with a token under Users rather than reusing your own login, and the role you give that user decides what the client is allowed to do. [Getting started](https://mkennedy.codes/docs/listmonk/user-guide/getting-started.html) walks through it.

### Documentation

📚 Full documentation lives at **[mkennedy.codes/docs/listmonk](https://mkennedy.codes/docs/listmonk/)**, including the [API Reference](https://mkennedy.codes/docs/listmonk/reference/). Three good places to start:

- 🚀 [Getting started](https://mkennedy.codes/docs/listmonk/user-guide/getting-started.html): install, create an API user, and make your first call.
- 🎯 [I want to…](https://mkennedy.codes/docs/listmonk/user-guide/i-want-to.html): everyday goals (unsubscribe someone, email a non-subscriber, schedule a newsletter) mapped to the call that does each.
- 🍳 [Recipes](https://mkennedy.codes/docs/listmonk/recipes/): copy-ready code for whole jobs, one page each, from a signup form to a nightly user sync.

🤖 Using a coding agent? Point it at the [Agent Skill](https://mkennedy.codes/docs/listmonk/skills.html) (a cheat sheet of the rules of this package) or at [llms-full.txt](https://mkennedy.codes/docs/listmonk/llms-full.txt), which holds the whole documentation (the API reference, guide, and recipes) in one file.

### Core Features

- ➕ **Add subscribers** and put them on your lists.
- 🙎 Get **subscriber details** by email, ID, UUID, and more.
- 📝 **Modify subscriber details** (including custom attribute collection).
- 🔍 **Search** your users based on app and custom attributes.
- 🏥 Check the **health and connectivity** of your instance.
- 👥 Retrieve your **segmentation lists**, list details, and subscribers.
- 🙅 Unsubscribe and block users who don't want to be contacted further, and unblock them if they come back.
- 💥 Completely delete a subscriber from your instance.
- 📧 Send transactional email with template data (e.g. password reset emails), including to people who are not subscribers.
- 📨 Manage campaign (bulk) emails from the API: find, create, preview, test, send, pause, and cancel them.
- 📎 Upload media and attach files to campaigns.
- 🎨 Find, edit, and create templates to control the overall look and feel of campaigns.
- 🗂️ Create, edit and delete lists.
- ⚡ **Async support**: every network call has an awaitable `_async` twin ([subscribers_async()](./reference/subscribers_async.md#listmonk.subscribers_async), [send_transactional_email_async()](./reference/send_transactional_email_async.md#listmonk.send_transactional_email_async), …).
- ✅ Fully type annotated and ships `py.typed`, so ty, mypy, and pyright type checking works out of the box.

### When something goes wrong

Bad news arrives in two shapes in this library. Some calls raise: [OperationNotAllowedError](./reference/errors.OperationNotAllowedError.md#listmonk.errors.OperationNotAllowedError) before you have logged in, `ValueError` for bad arguments, `httpx2.HTTPStatusError` for an error response (note the module: it is httpx2, not httpx), and [listmonk.errors.ValidationError](./reference/errors.ValidationError.md#listmonk.errors.ValidationError) for a response that is not JSON and for a bad URL or empty credentials in [set_url_base()](./reference/set_url_base.md#listmonk.set_url_base) and [login()](./reference/login.md#listmonk.login). Others hand you a `False` or a `None` and expect you to look: [login()](./reference/login.md#listmonk.login) returns `False` rather than raising, and most lookups return `None` when nothing matches ([list_by_id()](./reference/list_by_id.md#listmonk.list_by_id) raises instead). [Errors and troubleshooting](https://mkennedy.codes/docs/listmonk/user-guide/error-handling.html) has the full table, and a fix for each of the usual suspects:

- [OperationNotAllowedError: You must login before proceeding](https://mkennedy.codes/docs/listmonk/user-guide/error-handling.html#operationnotallowederror-you-must-login-before-proceeding)
- [403 Forbidden on an email lookup](https://mkennedy.codes/docs/listmonk/user-guide/error-handling.html#forbidden-403): the API user's role needs `subscribers:sql_query`.
- [test_campaign() raised 400: No known subscribers to test](https://mkennedy.codes/docs/listmonk/user-guide/error-handling.html#test_campaign-raised-400-no-known-subscribers-to-test)
- [SSL certificate verification failed](https://mkennedy.codes/docs/listmonk/user-guide/error-handling.html#ssl-certificate-verification-failed) against a self-hosted instance behind a corporate CA.

### Want to contribute?

This client does not cover every Listmonk endpoint yet; campaign analytics and bulk subscriber deletion, for example, are not implemented. PRs are welcome, but please open an issue first to see if the proposed feature fits with the direction of this library.

Enjoy.
