![Logo](assets/listmonk-banner.png)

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

It does not cover every endpoint yet. Campaign analytics and bulk subscriber deletion, for example, are not implemented. If you need one of those, open an issue first and then send a PR; they are welcome.

🔀 Async is planned but not yet implemented. With httpx2 underneath, it should be a small step when the time comes. Until then, the [web app guide](https://mkennedy.codes/docs/listmonk/user-guide/web-apps.html) shows how to call it from async views without blocking the event loop.

### Installation

``` bash
pip install listmonk    # or: uv add listmonk
```

It needs Python 3.10 or newer. You need two things from your Listmonk instance: its address, and an API user. Recent Listmonk versions want you to create a dedicated API user with a token under Users rather than reusing your own login, and the role you give that user decides what the client is allowed to do. [Getting started](https://mkennedy.codes/docs/listmonk/user-guide/getting-started.html) walks through it.

### Documentation

📚 Full documentation lives at **[mkennedy.codes/docs/listmonk](https://mkennedy.codes/docs/listmonk/)**, including the complete [API Reference](https://mkennedy.codes/docs/listmonk/reference/) for every function, model, and exception in the library.

🚶 New here? [A tour with Jane](https://mkennedy.codes/docs/listmonk/user-guide/tour.html) follows one subscriber from signup to goodbye in seven short scenes and touches most of the library on the way.

🎯 Know what you want to do? [I want to…](https://mkennedy.codes/docs/listmonk/user-guide/i-want-to.html) maps everyday goals (unsubscribe someone, email a non-subscriber, schedule a newsletter) to the call that does it.

📖 The [User Guide](https://mkennedy.codes/docs/listmonk/user-guide/getting-started.html) covers one topic per page: [using it in your web app](https://mkennedy.codes/docs/listmonk/user-guide/web-apps.html), [subscribers](https://mkennedy.codes/docs/listmonk/user-guide/subscribers.html), [lists](https://mkennedy.codes/docs/listmonk/user-guide/lists.html), [transactional email](https://mkennedy.codes/docs/listmonk/user-guide/transactional-email.html), [campaigns](https://mkennedy.codes/docs/listmonk/user-guide/campaigns.html), [templates](https://mkennedy.codes/docs/listmonk/user-guide/templates.html), [errors and troubleshooting](https://mkennedy.codes/docs/listmonk/user-guide/error-handling.html), [testing your integration](https://mkennedy.codes/docs/listmonk/user-guide/testing.html), and [how it works](https://mkennedy.codes/docs/listmonk/user-guide/how-it-works.html).

🍳 [Recipes](https://mkennedy.codes/docs/listmonk/recipes/) are copy-ready code for whole jobs, one page each: a signup form, an unsubscribe link, a receipt with a PDF, a password reset, syncing your user table, sending a newsletter, and a health check.

🤖 Using a coding agent? Point it at the [Agent Skill](https://mkennedy.codes/docs/listmonk/skills.html) (a cheat sheet of the rules of this package) or at [llms-full.txt](https://mkennedy.codes/docs/listmonk/llms-full.txt), which holds every signature and docstring in one file.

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
- ✅ Fully type annotated and ships `py.typed`, so ty, mypy, and pyright type checking works out of the box.

### When something goes wrong

Bad news arrives in two shapes in this library. Some calls raise: [OperationNotAllowedError](./reference/errors.OperationNotAllowedError.md#listmonk.errors.OperationNotAllowedError) before you have logged in, `ValueError` for bad arguments, `httpx2.HTTPStatusError` for an error response (note the module: it is httpx2, not httpx), and [listmonk.errors.ValidationError](./reference/errors.ValidationError.md#listmonk.errors.ValidationError) for a response that is not JSON and for a bad URL or empty credentials in [set_url_base()](./reference/set_url_base.md#listmonk.set_url_base) and [login()](./reference/login.md#listmonk.login). Others hand you a `False` or a `None` and expect you to look: [login()](./reference/login.md#listmonk.login) returns `False` rather than raising, and the lookups return `None` when nothing matches. [Errors and troubleshooting](https://mkennedy.codes/docs/listmonk/user-guide/error-handling.html) has the full table, and a fix for each of the usual suspects:

- [OperationNotAllowedError: You must login before proceeding](https://mkennedy.codes/docs/listmonk/user-guide/error-handling.html#operationnotallowederror-you-must-login-before-proceeding)
- [403 Forbidden on an email lookup](https://mkennedy.codes/docs/listmonk/user-guide/error-handling.html#forbidden-403): the API user's role needs `subscribers:sql_query`.
- [test_campaign() raised 400: No known subscribers to test](https://mkennedy.codes/docs/listmonk/user-guide/error-handling.html#test_campaign-raised-400-no-known-subscribers-to-test)
- [SSL certificate verification failed](https://mkennedy.codes/docs/listmonk/user-guide/error-handling.html#ssl-certificate-verification-failed) against a self-hosted instance behind a corporate CA.

### Want to contribute?

PRs are welcome. But please open an issue first to see if the proposed feature fits with the direction of this library.

Enjoy.
