import datetime
import json
import re
import sys
import typing
import urllib.parse
from importlib.metadata import version
from pathlib import Path
from typing import Any, Final, Literal, Optional, Union

import httpx2
import pydantic

from listmonk import models, urls
from listmonk.errors import ListmonkFileNotFoundError, OperationNotAllowedError, ValidationError
from listmonk.models import SubscriberStatuses

__version__ = version('listmonk')

# region global vars
url_base: Optional[str] = None
username: Optional[str] = None
password: Optional[str] = None
has_logged_in: bool = False

user_agent: str = (
    f'Listmonk-Client v{__version__} / '
    f'Python {sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro} / '
    f'{sys.platform.capitalize()}'
)

core_headers: dict[str, str] = {
    'Content-Type': 'application/json',
    'User-Agent': user_agent,
}

default_timeout: Final[httpx2.Timeout] = httpx2.Timeout(timeout=10)

# The same pattern Listmonk uses to check a campaign template for its content slot.
content_placeholder: Final[re.Pattern[str]] = re.compile(r'{{(\s+)?template\s+?"content"(\s+)?\.(\s+)?}}')


# endregion


# region def get_base_url() -> Optional[str]


def get_base_url() -> Optional[str]:
    """
    Return the configured base URL of your Listmonk instance.

    Each Listmonk instance lives at its own address, for example
    https://listmonk.somedomain.tech. This getter returns whatever value was
    previously stored by set_url_base().

    Returns:
        The base URL of your instance (without a trailing slash), or None if
        set_url_base() has not been called yet.

    Examples:
        >>> import listmonk
        >>> listmonk.set_url_base('https://listmonk.somedomain.tech/')
        >>> listmonk.get_base_url()
        'https://listmonk.somedomain.tech'
    """
    return url_base


# endregion


# region def set_url_base(url: str)


def set_url_base(url: str) -> None:
    """
    Set the base URL of your Listmonk instance for all subsequent calls.

    Each Listmonk instance lives at its own address, for example
    https://listmonk.somedomain.tech. This must be called before login() and
    any other API operation. Surrounding whitespace and any trailing slashes
    are removed.

    Args:
        url: The base URL of your instance, including the http:// or https://
            scheme but without the /api path segment.

    Raises:
        ValidationError: If url is empty or whitespace, or if it does not
            start with the http:// or https:// scheme.

    Examples:
        >>> import listmonk
        >>> listmonk.set_url_base('https://listmonk.somedomain.tech')
        >>> listmonk.login('admin', 'super-secret')
        True
    """
    url = (url or '').strip()
    if not url:
        raise ValidationError('URL must not be empty.')

    # noinspection HttpUrlsUsage
    if not url.startswith('http://') and not url.startswith('https://'):
        # noinspection HttpUrlsUsage
        raise ValidationError('The url must start with the HTTP scheme (http:// or https://).')

    global url_base
    url_base = url.rstrip('/')


# endregion


# region def login(user_name: str, pw: str, timeout_config: Optional[httpx2.Timeout] = None) -> bool


def login(user_name: str, pw: str, timeout_config: Optional[httpx2.Timeout] = None) -> bool:
    """
    Log into Listmonk and cache the credentials for the life of your app.

    The username and password are validated against the server's health
    endpoint using HTTP Basic auth. On success they are stored in module-level
    state and reused by every subsequent API call, so you only need to call
    this once. set_url_base() must be called first.

    Args:
        user_name: Your Listmonk username.
        pw: Your Listmonk password.
        timeout_config: Optional per-request timeout; defaults to 10 seconds.

    Returns:
        True if the credentials were accepted by the server. Returns False if
        the server rejected them or could not be reached (no HTTP error is
        raised in that case).

    Raises:
        OperationNotAllowedError: If the base URL has not been set via
            set_url_base().
        ValidationError: If user_name or pw is empty.

    Examples:
        >>> import listmonk
        >>> listmonk.set_url_base('https://listmonk.somedomain.tech')
        >>> listmonk.login('admin', 'super-secret')
        True
    """
    global has_logged_in, username, password

    if not url_base or not url_base.strip():
        raise OperationNotAllowedError('base_url must be set before you can call login.')

    validate_login(user_name, pw)
    username = user_name
    password = pw
    has_logged_in = server_accepts_credentials(timeout_config)

    return has_logged_in


async def login_async(user_name: str, pw: str, timeout_config: Optional[httpx2.Timeout] = None) -> bool:
    """
    Log into Listmonk and cache the credentials for the life of your app.

    The async twin of login(): await it. It takes the same arguments, returns the
    same result, and raises the same errors.

    The username and password are validated against the server's health
    endpoint using HTTP Basic auth. On success they are stored in module-level
    state and reused by every subsequent API call, so you only need to call
    this once. set_url_base() must be called first.

    Args:
        user_name: Your Listmonk username.
        pw: Your Listmonk password.
        timeout_config: Optional per-request timeout; defaults to 10 seconds.

    Returns:
        True if the credentials were accepted by the server. Returns False if
        the server rejected them or could not be reached (no HTTP error is
        raised in that case).

    Raises:
        OperationNotAllowedError: If the base URL has not been set via
            set_url_base().
        ValidationError: If user_name or pw is empty.

    Examples:
        >>> import listmonk
        >>> listmonk.set_url_base('https://listmonk.somedomain.tech')
        >>> await listmonk.login_async('admin', 'super-secret')
        True
    """
    global has_logged_in, username, password

    if not url_base or not url_base.strip():
        raise OperationNotAllowedError('base_url must be set before you can call login.')

    validate_login(user_name, pw)
    username = user_name
    password = pw
    has_logged_in = await server_accepts_credentials_async(timeout_config)

    return has_logged_in


# endregion

# region def validate_login(user_name: str, pw: str) -> None


def validate_login(user_name: str, pw: str) -> None:
    if not user_name:
        raise ValidationError('Username cannot be empty')
    if not pw:
        raise ValidationError('Password cannot be empty')


# endregion

# region def server_accepts_credentials(timeout_config: Optional[httpx2.Timeout] = None) -> bool


def server_accepts_credentials(timeout_config: Optional[httpx2.Timeout] = None) -> bool:
    """Never raises: login() reports a rejected or unreachable server as False."""
    # noinspection PyBroadException
    try:
        resp = api_get(urls.health, timeout_config)
        resp.raise_for_status()
        return True
    except Exception:
        return False


async def server_accepts_credentials_async(timeout_config: Optional[httpx2.Timeout] = None) -> bool:
    """Never raises: login_async() reports a rejected or unreachable server as False."""
    # noinspection PyBroadException
    try:
        resp = await api_get_async(urls.health, timeout_config)
        resp.raise_for_status()
        return True
    except Exception:
        return False


# endregion

# region def lists(timeout_config: Optional[httpx2.Timeout] = None) -> list[models.MailingList]


def lists(timeout_config: Optional[httpx2.Timeout] = None) -> list[models.MailingList]:
    """
    Get all mailing lists on the server.

    Retrieves every mailing list in a single request (paged at one large page),
    so no manual pagination is required.

    Args:
        timeout_config: Optional per-request timeout; defaults to 10 seconds.

    Returns:
        A list of MailingList objects with the full details of each list. Returns
        an empty list if the server has no mailing lists.

    Raises:
        OperationNotAllowedError: If the base URL is not set or you are not logged in.
        ValidationError: If the server returns an empty or invalid JSON response.
        httpx2.HTTPStatusError: If the server responds with a 4xx or 5xx status.

    Examples:
        >>> import listmonk
        >>> for lst in listmonk.lists():
        ...     print(lst.id, lst.name, lst.subscriber_count)
        1 Main Newsletter 1250
    """
    require_login()

    resp = api_get(f'{urls.lists}?page=1&per_page=1000000', timeout_config)
    data = parsed_json(resp)
    return [models.MailingList(**d) for d in data.get('data', {}).get('results', [])]


async def lists_async(timeout_config: Optional[httpx2.Timeout] = None) -> list[models.MailingList]:
    """
    Get all mailing lists on the server.

    The async twin of lists(): await it. It takes the same arguments, returns the
    same result, and raises the same errors.

    Retrieves every mailing list in a single request (paged at one large page),
    so no manual pagination is required.

    Args:
        timeout_config: Optional per-request timeout; defaults to 10 seconds.

    Returns:
        A list of MailingList objects with the full details of each list. Returns
        an empty list if the server has no mailing lists.

    Raises:
        OperationNotAllowedError: If the base URL is not set or you are not logged in.
        ValidationError: If the server returns an empty or invalid JSON response.
        httpx2.HTTPStatusError: If the server responds with a 4xx or 5xx status.

    Examples:
        >>> import listmonk
        >>> for lst in await listmonk.lists_async():
        ...     print(lst.id, lst.name, lst.subscriber_count)
        1 Main Newsletter 1250
    """
    require_login()

    resp = await api_get_async(f'{urls.lists}?page=1&per_page=1000000', timeout_config)
    data = parsed_json(resp)
    return [models.MailingList(**d) for d in data.get('data', {}).get('results', [])]


# endregion


# region def list_by_id(list_id: int, timeout_config: Optional[httpx2.Timeout] = None) -> models.MailingList


def list_by_id(list_id: int, timeout_config: Optional[httpx2.Timeout] = None) -> models.MailingList:
    """
    Get the full details of a single mailing list by its ID.

    Args:
        list_id: The numeric ID of the list to retrieve, e.g. 7.
        timeout_config: Optional per-request timeout; defaults to 10 seconds.

    Returns:
        A MailingList object with the full details of the requested list.

    Raises:
        OperationNotAllowedError: If the base URL is not set or you are not logged in.
        ValidationError: If the server returns an empty or invalid JSON response, no list,
            a different list, a list it cannot parse, or a result set that does not contain
            the requested list_id (a workaround for a known Listmonk server quirk).
        httpx2.HTTPStatusError: If the server responds with a 4xx or 5xx status.

    Examples:
        >>> import listmonk
        >>> lst = listmonk.list_by_id(7)
        >>> lst.name, lst.optin
        ('Course Announcements', 'double')
    """
    require_login()

    resp = api_get(urls.lst.format(list_id=list_id), timeout_config)
    return mailing_list_from(parsed_json(resp), list_id)


async def list_by_id_async(list_id: int, timeout_config: Optional[httpx2.Timeout] = None) -> models.MailingList:
    """
    Get the full details of a single mailing list by its ID.

    The async twin of list_by_id(): await it. It takes the same arguments, returns the
    same result, and raises the same errors.

    Args:
        list_id: The numeric ID of the list to retrieve, e.g. 7.
        timeout_config: Optional per-request timeout; defaults to 10 seconds.

    Returns:
        A MailingList object with the full details of the requested list.

    Raises:
        OperationNotAllowedError: If the base URL is not set or you are not logged in.
        ValidationError: If the server returns an empty or invalid JSON response, no list,
            a different list, a list it cannot parse, or a result set that does not contain
            the requested list_id (a workaround for a known Listmonk server quirk).
        httpx2.HTTPStatusError: If the server responds with a 4xx or 5xx status.

    Examples:
        >>> import listmonk
        >>> lst = await listmonk.list_by_id_async(7)
        >>> lst.name, lst.optin
        ('Course Announcements', 'double')
    """
    require_login()

    resp = await api_get_async(urls.lst.format(list_id=list_id), timeout_config)
    return mailing_list_from(parsed_json(resp), list_id)


def mailing_list_from(data: dict[str, Any], list_id: int) -> models.MailingList:
    lst_data: dict[str, Any] = data.get('data') or {}

    # Some Listmonk versions answer with a page of lists rather than the one asked for:
    # https://github.com/knadh/listmonk/issues/2117
    if 'results' in lst_data:
        results: list[dict[str, Any]] = lst_data['results'] or []
        lst_data = next((lst for lst in results if lst.get('id') == list_id), {})

    if lst_data.get('id') != list_id:
        raise ValidationError(f'List with ID {list_id} not found.')

    try:
        return models.MailingList(**lst_data)
    except pydantic.ValidationError as e:
        raise ValidationError(f'List with ID {list_id} came back in a shape the client cannot read: {e}') from e


# endregion

# region def subscribers(query_text: Optional[str] = None, list_id: Optional[int] = None, timeout_config: Optional[httpx2.Timeout] = None) -> list[models.Subscriber]  # noqa: E501


def subscribers(
    query_text: Optional[str] = None, list_id: Optional[int] = None, timeout_config: Optional[httpx2.Timeout] = None
) -> list[models.Subscriber]:
    """
    Get the list of subscribers matching the given criteria, or all subscribers if no criteria are given.

    Results are fetched page by page (500 per page) and combined, so a broad query may issue
    several HTTP requests and return a large list. Subscribers are ordered by ``updated_at`` descending.

    Args:
        query_text: Optional SQL-like filter applied server-side, e.g.
            ``"subscribers.attribs->>'city' = 'Portland'"``. See
            https://listmonk.app/docs/querying-and-segmentation/ for the syntax. Defaults to None (no filter).
        list_id: Optional list ID; when given, only subscribers belonging to that list
            (and matching ``query_text``, if any) are returned. Defaults to None.
        timeout_config: Optional per-request timeout; defaults to 10 seconds.

    Returns:
        A list of models.Subscriber objects matching the criteria. Returns an empty list
        (never None) if nothing matches.

    Raises:
        OperationNotAllowedError: If the base URL has not been set or you have not logged in.
        ValidationError: If the server returns an empty body or invalid JSON.
        httpx2.HTTPStatusError: If the server responds with a 4xx or 5xx status.

    Examples:
        >>> import listmonk
        >>> on_list = listmonk.subscribers(list_id=3)
        >>> in_portland = listmonk.subscribers(query_text="subscribers.attribs->>'city' = 'Portland'")
        >>> len(on_list), len(in_portland)
        (1250, 42)
    """
    require_login()

    raw_results: list[dict[str, Any]] = []
    page_num = 0
    more = True
    while more:
        page_num += 1
        page_results, more = subscriber_page(page_num, list_id, query_text, timeout_config)
        raw_results.extend(page_results)
        # Logging someday: print(f"subscribers(): Got {len(raw_results)} so far on page {page_num}, more? {more}")

    return [models.Subscriber(**d) for d in raw_results]


async def subscribers_async(
    query_text: Optional[str] = None, list_id: Optional[int] = None, timeout_config: Optional[httpx2.Timeout] = None
) -> list[models.Subscriber]:
    """
    Get the list of subscribers matching the given criteria, or all subscribers if no criteria are given.

    The async twin of subscribers(): await it. It takes the same arguments, returns the
    same result, and raises the same errors.

    Results are fetched page by page (500 per page) and combined, so a broad query may issue
    several HTTP requests and return a large list. Subscribers are ordered by ``updated_at`` descending.

    Args:
        query_text: Optional SQL-like filter applied server-side, e.g.
            ``"subscribers.attribs->>'city' = 'Portland'"``. See
            https://listmonk.app/docs/querying-and-segmentation/ for the syntax. Defaults to None (no filter).
        list_id: Optional list ID; when given, only subscribers belonging to that list
            (and matching ``query_text``, if any) are returned. Defaults to None.
        timeout_config: Optional per-request timeout; defaults to 10 seconds.

    Returns:
        A list of models.Subscriber objects matching the criteria. Returns an empty list
        (never None) if nothing matches.

    Raises:
        OperationNotAllowedError: If the base URL has not been set or you have not logged in.
        ValidationError: If the server returns an empty body or invalid JSON.
        httpx2.HTTPStatusError: If the server responds with a 4xx or 5xx status.

    Examples:
        >>> import listmonk
        >>> on_list = await listmonk.subscribers_async(list_id=3)
        >>> in_portland = await listmonk.subscribers_async(query_text="subscribers.attribs->>'city' = 'Portland'")
        >>> len(on_list), len(in_portland)
        (1250, 42)
    """
    require_login()

    raw_results: list[dict[str, Any]] = []
    page_num = 0
    more = True
    while more:
        page_num += 1
        page_results, more = await subscriber_page_async(page_num, list_id, query_text, timeout_config)
        raw_results.extend(page_results)
        # Logging someday: print(f"subscribers_async(): Got {len(raw_results)} so far on page {page_num}, more? {more}")

    return [models.Subscriber(**d) for d in raw_results]


# endregion

# region def subscriber_page(page_num: int, list_id: Optional[int], query_text: Optional[str], timeout_config: Optional[httpx2.Timeout] = None) -> tuple[list[dict[str, Any]], bool]  # noqa: E501


def subscriber_page(
    page_num: int, list_id: Optional[int], query_text: Optional[str], timeout_config: Optional[httpx2.Timeout] = None
) -> tuple[list[dict[str, Any]], bool]:
    """Fetch one page of subscribers, and whether more pages follow it."""
    resp = api_get(subscriber_page_path(page_num, list_id, query_text), timeout_config)
    return subscriber_page_results(parsed_json(resp), page_num)


async def subscriber_page_async(
    page_num: int, list_id: Optional[int], query_text: Optional[str], timeout_config: Optional[httpx2.Timeout] = None
) -> tuple[list[dict[str, Any]], bool]:
    """Fetch one page of subscribers, and whether more pages follow it."""
    resp = await api_get_async(subscriber_page_path(page_num, list_id, query_text), timeout_config)
    return subscriber_page_results(parsed_json(resp), page_num)


subscribers_per_page: Final[int] = 500


def subscriber_page_path(page_num: int, list_id: Optional[int], query_text: Optional[str]) -> str:
    path = f'{urls.subscribers}?page={page_num}&per_page={subscribers_per_page}&order_by=updated_at&order=DESC'
    if list_id:
        path += f'&list_id={list_id}'
    if query_text:
        path += f'&{urllib.parse.urlencode({"query": query_text})}'
    return path


def subscriber_page_results(raw_data: dict[str, Any], page_num: int) -> tuple[list[dict[str, Any]], bool]:
    data = raw_data['data']
    more = subscribers_per_page * page_num < data.get('total', 0)
    return data.get('results', []), more


# endregion

# region def subscriber_by_email(email: str, timeout_config: Optional[httpx2.Timeout] = None) -> Optional[models.Subscriber]  # noqa: E501


def subscriber_by_email(email: str, timeout_config: Optional[httpx2.Timeout] = None) -> Optional[models.Subscriber]:
    """
    Retrieve a single subscriber by their email address (e.g. "some_user@talkpython.fm").

    The email is matched case-insensitively and without surrounding whitespace, the same
    way Listmonk enforces email uniqueness, and the first matching subscriber is returned.
    The address is sent as a quoted SQL literal (embedded quotes escaped, the whole filter
    URL-encoded), so untrusted input cannot widen the match.

    Args:
        email: Email address of the subscriber to look up (e.g. "some_user@talkpython.fm").
        timeout_config: Optional per-request timeout; defaults to 10 seconds.

    Returns:
        The matching models.Subscriber, or None if no subscriber has that email.

    Raises:
        OperationNotAllowedError: If the base URL has not been set or you have not logged in.
        ValidationError: If the server returns an empty body or invalid JSON.
        httpx2.HTTPStatusError: If the server responds with a 4xx or 5xx status.

    Examples:
        >>> import listmonk
        >>> sub = listmonk.subscriber_by_email('some_user@talkpython.fm')
        >>> sub.id if sub else None
        201
    """
    require_login()

    email_filter = subscriber_filter('LOWER(subscribers.email)', email.strip().lower())
    resp = api_get(f'{urls.subscribers}?page=1&per_page=100&{email_filter}', timeout_config)
    raw_data = parsed_json(resp)
    results: list[dict[str, Any]] = raw_data['data']['results']

    if not results:
        return None

    return models.Subscriber(**results[0])


async def subscriber_by_email_async(
    email: str, timeout_config: Optional[httpx2.Timeout] = None
) -> Optional[models.Subscriber]:
    """
    Retrieve a single subscriber by their email address (e.g. "some_user@talkpython.fm").

    The async twin of subscriber_by_email(): await it. It takes the same arguments, returns the
    same result, and raises the same errors.

    The email is matched case-insensitively and without surrounding whitespace, the same
    way Listmonk enforces email uniqueness, and the first matching subscriber is returned.
    The address is sent as a quoted SQL literal (embedded quotes escaped, the whole filter
    URL-encoded), so untrusted input cannot widen the match.

    Args:
        email: Email address of the subscriber to look up (e.g. "some_user@talkpython.fm").
        timeout_config: Optional per-request timeout; defaults to 10 seconds.

    Returns:
        The matching models.Subscriber, or None if no subscriber has that email.

    Raises:
        OperationNotAllowedError: If the base URL has not been set or you have not logged in.
        ValidationError: If the server returns an empty body or invalid JSON.
        httpx2.HTTPStatusError: If the server responds with a 4xx or 5xx status.

    Examples:
        >>> import listmonk
        >>> sub = await listmonk.subscriber_by_email_async('some_user@talkpython.fm')
        >>> sub.id if sub else None
        201
    """
    require_login()

    email_filter = subscriber_filter('LOWER(subscribers.email)', email.strip().lower())
    resp = await api_get_async(f'{urls.subscribers}?page=1&per_page=100&{email_filter}', timeout_config)
    raw_data = parsed_json(resp)
    results: list[dict[str, Any]] = raw_data['data']['results']

    if not results:
        return None

    return models.Subscriber(**results[0])


# endregion

# region def subscriber_by_id(subscriber_id: int, timeout_config: Optional[httpx2.Timeout] = None) -> Optional[models.Subscriber]  # noqa: E501


def subscriber_by_id(
    subscriber_id: int, timeout_config: Optional[httpx2.Timeout] = None
) -> Optional[models.Subscriber]:
    """
    Retrieve a single subscriber by their numeric Listmonk ID (e.g. 201).

    This uses Listmonk's direct ``GET /api/subscribers/{id}`` endpoint, so unlike
    subscriber_by_email() and subscriber_by_uuid() it does not need the
    ``subscribers:sql_query`` permission. Listmonk answers an unknown ID with HTTP 400,
    which is reported here as None rather than raised.

    Args:
        subscriber_id: Numeric ID of the subscriber to look up (e.g. 201).
        timeout_config: Optional per-request timeout; defaults to 10 seconds.

    Returns:
        The matching models.Subscriber, or None if no subscriber has that ID.

    Raises:
        OperationNotAllowedError: If the base URL has not been set or you have not logged in.
        ValidationError: If the server returns an empty body or invalid JSON.
        httpx2.HTTPStatusError: If the server responds with a 4xx or 5xx status other than
            the 400 it uses for an unknown ID (for example a 403 when the API user may not
            read that subscriber's lists).

    Examples:
        >>> import listmonk
        >>> sub = listmonk.subscriber_by_id(201)
        >>> sub.email if sub else None
        'some_user@talkpython.fm'
    """
    require_login()

    resp = api_get(urls.subscriber.format(subscriber_id=subscriber_id), timeout_config)
    if resp.status_code == 400:
        return None

    raw_data = parsed_json(resp)
    sub_data = raw_data.get('data')
    if not sub_data:
        return None

    return models.Subscriber(**sub_data)


async def subscriber_by_id_async(
    subscriber_id: int, timeout_config: Optional[httpx2.Timeout] = None
) -> Optional[models.Subscriber]:
    """
    Retrieve a single subscriber by their numeric Listmonk ID (e.g. 201).

    The async twin of subscriber_by_id(): await it. It takes the same arguments, returns the
    same result, and raises the same errors.

    This uses Listmonk's direct ``GET /api/subscribers/{id}`` endpoint, so unlike
    subscriber_by_email_async() and subscriber_by_uuid_async() it does not need the
    ``subscribers:sql_query`` permission. Listmonk answers an unknown ID with HTTP 400,
    which is reported here as None rather than raised.

    Args:
        subscriber_id: Numeric ID of the subscriber to look up (e.g. 201).
        timeout_config: Optional per-request timeout; defaults to 10 seconds.

    Returns:
        The matching models.Subscriber, or None if no subscriber has that ID.

    Raises:
        OperationNotAllowedError: If the base URL has not been set or you have not logged in.
        ValidationError: If the server returns an empty body or invalid JSON.
        httpx2.HTTPStatusError: If the server responds with a 4xx or 5xx status other than
            the 400 it uses for an unknown ID (for example a 403 when the API user may not
            read that subscriber's lists).

    Examples:
        >>> import listmonk
        >>> sub = await listmonk.subscriber_by_id_async(201)
        >>> sub.email if sub else None
        'some_user@talkpython.fm'
    """
    require_login()

    resp = await api_get_async(urls.subscriber.format(subscriber_id=subscriber_id), timeout_config)
    if resp.status_code == 400:
        return None

    raw_data = parsed_json(resp)
    sub_data = raw_data.get('data')
    if not sub_data:
        return None

    return models.Subscriber(**sub_data)


# endregion

# region def subscriber_by_uuid(subscriber_uuid: str, timeout_config: Optional[httpx2.Timeout] = None) -> Optional[models.Subscriber]  # noqa: E501


def subscriber_by_uuid(
    subscriber_uuid: str, timeout_config: Optional[httpx2.Timeout] = None
) -> Optional[models.Subscriber]:
    """
    Retrieve a single subscriber by their UUID (e.g. "c37786af-e6ab-4260-9b49-740a8cd6a7ed").

    The UUID is matched against ``subscribers.uuid`` on the server and the first matching
    subscriber is returned. The value is sent as a quoted SQL literal, so a malformed UUID
    matches nothing rather than widening the filter.

    Args:
        subscriber_uuid: UUID of the subscriber to look up (e.g. "c37786af-e6ab-4260-9b49-740a8cd6a7ed").
        timeout_config: Optional per-request timeout; defaults to 10 seconds.

    Returns:
        The matching models.Subscriber, or None if no subscriber has that UUID.

    Raises:
        OperationNotAllowedError: If the base URL has not been set or you have not logged in.
        ValidationError: If the server returns an empty body or invalid JSON.
        httpx2.HTTPStatusError: If the server responds with a 4xx or 5xx status.

    Examples:
        >>> import listmonk
        >>> sub = listmonk.subscriber_by_uuid('c37786af-e6ab-4260-9b49-740a8cd6a7ed')
        >>> sub.email if sub else None
        'some_user@talkpython.fm'
    """
    require_login()

    path = f'{urls.subscribers}?page=1&per_page=100&{subscriber_filter("subscribers.uuid", subscriber_uuid)}'
    resp = api_get(path, timeout_config)
    raw_data = parsed_json(resp)
    results: list[dict[str, Any]] = raw_data['data']['results']

    if not results:
        return None

    return models.Subscriber(**results[0])


async def subscriber_by_uuid_async(
    subscriber_uuid: str, timeout_config: Optional[httpx2.Timeout] = None
) -> Optional[models.Subscriber]:
    """
    Retrieve a single subscriber by their UUID (e.g. "c37786af-e6ab-4260-9b49-740a8cd6a7ed").

    The async twin of subscriber_by_uuid(): await it. It takes the same arguments, returns the
    same result, and raises the same errors.

    The UUID is matched against ``subscribers.uuid`` on the server and the first matching
    subscriber is returned. The value is sent as a quoted SQL literal, so a malformed UUID
    matches nothing rather than widening the filter.

    Args:
        subscriber_uuid: UUID of the subscriber to look up (e.g. "c37786af-e6ab-4260-9b49-740a8cd6a7ed").
        timeout_config: Optional per-request timeout; defaults to 10 seconds.

    Returns:
        The matching models.Subscriber, or None if no subscriber has that UUID.

    Raises:
        OperationNotAllowedError: If the base URL has not been set or you have not logged in.
        ValidationError: If the server returns an empty body or invalid JSON.
        httpx2.HTTPStatusError: If the server responds with a 4xx or 5xx status.

    Examples:
        >>> import listmonk
        >>> sub = await listmonk.subscriber_by_uuid_async('c37786af-e6ab-4260-9b49-740a8cd6a7ed')
        >>> sub.email if sub else None
        'some_user@talkpython.fm'
    """
    require_login()

    path = f'{urls.subscribers}?page=1&per_page=100&{subscriber_filter("subscribers.uuid", subscriber_uuid)}'
    resp = await api_get_async(path, timeout_config)
    raw_data = parsed_json(resp)
    results: list[dict[str, Any]] = raw_data['data']['results']

    if not results:
        return None

    return models.Subscriber(**results[0])


# endregion

# region def subscriber_filter(column: str, value: str) -> str


def subscriber_filter(column: str, value: str) -> str:
    """
    Build the URL-encoded ``query=`` parameter for an exact match of ``column`` (an SQL expression
    such as ``subscribers.uuid``) against ``value``.

    Listmonk runs ``query`` as raw SQL, so the value is quoted as a SQL string literal with
    embedded single quotes doubled. Otherwise ``x' OR true --`` would match the first
    subscriber on the server instead of nobody.
    """
    literal = value.replace("'", "''")
    return urllib.parse.urlencode({'query': f"{column}='{literal}'"})


# endregion

# region def create_subscriber(
#       email: str, name: Optional[str] = None, list_ids: Optional[set[int]] = None, pre_confirm: bool = False,
#       attribs: Optional[dict[str, Any]] = None, timeout_config: Optional[httpx2.Timeout] = None
# )


def create_subscriber(
    email: str,
    name: Optional[str] = None,
    list_ids: Optional[set[int]] = None,
    pre_confirm: bool = False,
    attribs: Optional[dict[str, Any]] = None,
    timeout_config: Optional[httpx2.Timeout] = None,
) -> models.Subscriber:
    """
    Create a new subscriber on the Listmonk server.

    The email is lowercased and stripped and the name is stripped before the request is sent.
    The subscriber is always created with a global status of ``enabled``.

    Args:
        email: Email address of the subscriber. Required and must be non-empty after stripping.
        name: Full name (e.g. "first last") of the subscriber. Defaults to None (stored as an empty string).
        list_ids: Set of list IDs to subscribe this person to. Defaults to None (no lists).
        pre_confirm: When True, mark the new subscriptions as confirmed immediately so no
            double opt-in confirmation email is sent. Defaults to False.
        attribs: Custom attributes to store on the subscriber record (queryable in the
            subscriber UI). Defaults to None (stored as an empty dict).
        timeout_config: Optional per-request timeout; defaults to 10 seconds.

    Returns:
        The newly created models.Subscriber, populated by the server with its ID, UUID, and more.

    Raises:
        ValueError: If email is empty.
        OperationNotAllowedError: If the base URL has not been set or you have not logged in.
        ValidationError: If the server returns an empty body or invalid JSON.
        httpx2.HTTPStatusError: If the server rejects the request (e.g. a 4xx for a duplicate
            email) or returns a 5xx status.

    Examples:
        >>> import listmonk
        >>> sub = listmonk.create_subscriber(
        ...     email='some_user@talkpython.fm',
        ...     name='Some User',
        ...     list_ids={1, 4},
        ...     pre_confirm=True,
        ...     attribs={'city': 'Portland'},
        ... )
        >>> sub.id
        201
    """
    require_login()
    payload = new_subscriber_payload(email, name, list_ids, pre_confirm, attribs)

    resp = api_post(urls.subscribers, timeout_config, json=payload)
    return models.Subscriber(**parsed_json(resp)['data'])


async def create_subscriber_async(
    email: str,
    name: Optional[str] = None,
    list_ids: Optional[set[int]] = None,
    pre_confirm: bool = False,
    attribs: Optional[dict[str, Any]] = None,
    timeout_config: Optional[httpx2.Timeout] = None,
) -> models.Subscriber:
    """
    Create a new subscriber on the Listmonk server.

    The async twin of create_subscriber(): await it. It takes the same arguments, returns the
    same result, and raises the same errors.

    The email is lowercased and stripped and the name is stripped before the request is sent.
    The subscriber is always created with a global status of ``enabled``.

    Args:
        email: Email address of the subscriber. Required and must be non-empty after stripping.
        name: Full name (e.g. "first last") of the subscriber. Defaults to None (stored as an empty string).
        list_ids: Set of list IDs to subscribe this person to. Defaults to None (no lists).
        pre_confirm: When True, mark the new subscriptions as confirmed immediately so no
            double opt-in confirmation email is sent. Defaults to False.
        attribs: Custom attributes to store on the subscriber record (queryable in the
            subscriber UI). Defaults to None (stored as an empty dict).
        timeout_config: Optional per-request timeout; defaults to 10 seconds.

    Returns:
        The newly created models.Subscriber, populated by the server with its ID, UUID, and more.

    Raises:
        ValueError: If email is empty.
        OperationNotAllowedError: If the base URL has not been set or you have not logged in.
        ValidationError: If the server returns an empty body or invalid JSON.
        httpx2.HTTPStatusError: If the server rejects the request (e.g. a 4xx for a duplicate
            email) or returns a 5xx status.

    Examples:
        >>> import listmonk
        >>> sub = await listmonk.create_subscriber_async(
        ...     email='some_user@talkpython.fm',
        ...     name='Some User',
        ...     list_ids={1, 4},
        ...     pre_confirm=True,
        ...     attribs={'city': 'Portland'},
        ... )
        >>> sub.id
        201
    """
    require_login()
    payload = new_subscriber_payload(email, name, list_ids, pre_confirm, attribs)

    resp = await api_post_async(urls.subscribers, timeout_config, json=payload)
    return models.Subscriber(**parsed_json(resp)['data'])


def new_subscriber_payload(
    email: str,
    name: Optional[str],
    list_ids: Optional[set[int]],
    pre_confirm: bool,
    attribs: Optional[dict[str, Any]],
) -> dict[str, Any]:
    email = (email or '').lower().strip()
    name = (name or '').strip()
    if not email:
        raise ValueError('Email is required')
    model = models.CreateSubscriberModel(
        email=email,
        name=name,
        status='enabled',
        lists=list(list_ids or []),
        preconfirm_subscriptions=pre_confirm,
        attribs=attribs or {},
    )
    return model.model_dump()


# endregion

# region def delete_subscriber(email: Optional[str] = None, overriding_subscriber_id: Optional[int] = None, timeout_config: Optional[httpx2.Timeout] = None) -> bool  # noqa: E501


def delete_subscriber(
    email: Optional[str] = None,
    overriding_subscriber_id: Optional[int] = None,
    timeout_config: Optional[httpx2.Timeout] = None,
) -> bool:
    """
    Completely delete a subscriber from your system (as if they were never there).

    If your goal is to unsubscribe them rather than erase them, use block_subscriber instead. The email is
    normalized (lowercased and stripped) before lookup. When both arguments are given, overriding_subscriber_id
    takes precedence.

    Args:
        email: Email of the subscriber to delete. Required unless overriding_subscriber_id is provided.
        overriding_subscriber_id: Optional ID of the subscriber to delete; takes precedence over email.
        timeout_config: Optional per-request timeout; defaults to 10 seconds.

    Returns:
        True if the subscriber was successfully deleted. False if no subscriber matched the given email
        (when no overriding id was provided) or if the server reported the delete as unsuccessful.

    Raises:
        ValueError: If neither email nor overriding_subscriber_id is provided.
        OperationNotAllowedError: If the base URL is not set or you are not logged in.
        httpx2.HTTPStatusError: If the server responds with a 4xx or 5xx status.
        ValidationError: If the server returns an empty or invalid JSON response.

    Examples:
        >>> import listmonk
        >>> listmonk.delete_subscriber('some_user@talkpython.fm')
        True
        >>> listmonk.delete_subscriber(overriding_subscriber_id=201)
        True
    """
    require_login()
    email = (email or '').lower().strip()
    if not email and not overriding_subscriber_id:
        raise ValueError('Email is required')

    subscriber_id = overriding_subscriber_id
    if not subscriber_id:
        subscriber = subscriber_by_email(email, timeout_config)
        if not subscriber:
            return False
        subscriber_id = subscriber.id

    resp = api_delete(urls.subscriber.format(subscriber_id=subscriber_id), timeout_config)
    return bool(parsed_json(resp).get('data'))


async def delete_subscriber_async(
    email: Optional[str] = None,
    overriding_subscriber_id: Optional[int] = None,
    timeout_config: Optional[httpx2.Timeout] = None,
) -> bool:
    """
    Completely delete a subscriber from your system (as if they were never there).

    The async twin of delete_subscriber(): await it. It takes the same arguments, returns the
    same result, and raises the same errors.

    If your goal is to unsubscribe them rather than erase them, use block_subscriber_async instead. The email is
    normalized (lowercased and stripped) before lookup. When both arguments are given, overriding_subscriber_id
    takes precedence.

    Args:
        email: Email of the subscriber to delete. Required unless overriding_subscriber_id is provided.
        overriding_subscriber_id: Optional ID of the subscriber to delete; takes precedence over email.
        timeout_config: Optional per-request timeout; defaults to 10 seconds.

    Returns:
        True if the subscriber was successfully deleted. False if no subscriber matched the given email
        (when no overriding id was provided) or if the server reported the delete as unsuccessful.

    Raises:
        ValueError: If neither email nor overriding_subscriber_id is provided.
        OperationNotAllowedError: If the base URL is not set or you are not logged in.
        httpx2.HTTPStatusError: If the server responds with a 4xx or 5xx status.
        ValidationError: If the server returns an empty or invalid JSON response.

    Examples:
        >>> import listmonk
        >>> await listmonk.delete_subscriber_async('some_user@talkpython.fm')
        True
        >>> await listmonk.delete_subscriber_async(overriding_subscriber_id=201)
        True
    """
    require_login()
    email = (email or '').lower().strip()
    if not email and not overriding_subscriber_id:
        raise ValueError('Email is required')

    subscriber_id = overriding_subscriber_id
    if not subscriber_id:
        subscriber = await subscriber_by_email_async(email, timeout_config)
        if not subscriber:
            return False
        subscriber_id = subscriber.id

    resp = await api_delete_async(urls.subscriber.format(subscriber_id=subscriber_id), timeout_config)
    return bool(parsed_json(resp).get('data'))


# endregion

# region def confirm_optin(subscriber_uuid: str, list_uuid: str, timeout_config: Optional[httpx2.Timeout] = None) -> bool  # noqa: E501


def confirm_optin(subscriber_uuid: str, list_uuid: str, timeout_config: Optional[httpx2.Timeout] = None) -> bool:
    """
    Confirm a subscriber's opt-in to a list via the API.

    For opt-in lists, subscribers are added as unconfirmed first. Call this to opt them in, but only when they are
    genuinely opting in (for example, from your own opt-in form handled in your code). This submits the public
    opt-in form on the subscription endpoint rather than calling a JSON API, so HTTP errors are reported as a
    False return value rather than raised.

    Args:
        subscriber_uuid: The Subscriber.uuid value for the subscriber. Must be non-empty.
        list_uuid: The MailingList.uuid value for the list. Must be non-empty.
        timeout_config: Optional per-request timeout; defaults to 10 seconds.

    Returns:
        True if the opt-in succeeded, False if the server responded with a non-success status.

    Raises:
        ValueError: If subscriber_uuid or list_uuid is empty.
        OperationNotAllowedError: If the base URL is not set or you are not logged in.

    Examples:
        >>> import listmonk
        >>> sub = listmonk.subscriber_by_email('some_user@talkpython.fm')
        >>> lst = listmonk.list_by_id(7)
        >>> listmonk.confirm_optin(sub.uuid, lst.uuid)
        True
    """
    require_login()
    if not subscriber_uuid:
        raise ValueError('subscriber_uuid is required')
    if not list_uuid:
        raise ValueError('list_uuid is required')

    # There is no JSON API for this, so it submits the public opt-in form, without the JSON headers.
    payload = {
        'l': list_uuid,
        'confirm': 'true',
    }
    resp = api_post(urls.opt_in.format(subscriber_uuid=subscriber_uuid), timeout_config, data=payload, headers={})
    try:
        resp.raise_for_status()
    except httpx2.HTTPStatusError:
        return False

    return True


async def confirm_optin_async(
    subscriber_uuid: str, list_uuid: str, timeout_config: Optional[httpx2.Timeout] = None
) -> bool:
    """
    Confirm a subscriber's opt-in to a list via the API.

    The async twin of confirm_optin(): await it. It takes the same arguments, returns the
    same result, and raises the same errors.

    For opt-in lists, subscribers are added as unconfirmed first. Call this to opt them in, but only when they are
    genuinely opting in (for example, from your own opt-in form handled in your code). This submits the public
    opt-in form on the subscription endpoint rather than calling a JSON API, so HTTP errors are reported as a
    False return value rather than raised.

    Args:
        subscriber_uuid: The Subscriber.uuid value for the subscriber. Must be non-empty.
        list_uuid: The MailingList.uuid value for the list. Must be non-empty.
        timeout_config: Optional per-request timeout; defaults to 10 seconds.

    Returns:
        True if the opt-in succeeded, False if the server responded with a non-success status.

    Raises:
        ValueError: If subscriber_uuid or list_uuid is empty.
        OperationNotAllowedError: If the base URL is not set or you are not logged in.

    Examples:
        >>> import listmonk
        >>> sub = await listmonk.subscriber_by_email_async('some_user@talkpython.fm')
        >>> lst = await listmonk.list_by_id_async(7)
        >>> await listmonk.confirm_optin_async(sub.uuid, lst.uuid)
        True
    """
    require_login()
    if not subscriber_uuid:
        raise ValueError('subscriber_uuid is required')
    if not list_uuid:
        raise ValueError('list_uuid is required')

    # There is no JSON API for this, so it submits the public opt-in form, without the JSON headers.
    payload = {
        'l': list_uuid,
        'confirm': 'true',
    }
    resp = await api_post_async(
        urls.opt_in.format(subscriber_uuid=subscriber_uuid), timeout_config, data=payload, headers={}
    )
    try:
        resp.raise_for_status()
    except httpx2.HTTPStatusError:
        return False

    return True


# endregion

# region def add_subscribers_to_lists(subscriber_ids: typing.Iterable[int], list_ids: typing.Iterable[int], timeout_config: Optional[httpx2.Timeout] = None, status: str = 'confirmed') -> bool  # noqa: E501


def add_subscribers_to_lists(
    subscriber_ids: typing.Iterable[int],
    list_ids: typing.Iterable[int],
    timeout_config: Optional[httpx2.Timeout] = None,
    status: str = 'confirmed',
) -> bool:
    """
    Add a number of subscribers to a number of lists in a single bulk operation.

    Subscribers already on a target list have that subscription set to ``status`` as well, including ones
    that are ``unsubscribed``. So ``status='confirmed'`` resubscribes someone who had left a list.

    Args:
        subscriber_ids: An iterable of subscriber IDs to add. Duplicates are de-duplicated.
        list_ids: An iterable of target list IDs to subscribe them to. Duplicates are de-duplicated.
        timeout_config: Optional per-request timeout; defaults to 10 seconds.
        status: The subscription status to assign on the target lists, e.g. 'confirmed' or 'unconfirmed'.
            Defaults to 'confirmed'.

    Returns:
        True on success. False if either ID set is empty or contains only 0, or if the server responds with an
        error status.

    Raises:
        OperationNotAllowedError: If the base URL is not set or you are not logged in.

    Examples:
        >>> import listmonk
        >>> listmonk.add_subscribers_to_lists([201, 202], [4, 6])
        True
    """
    require_login()

    payload = add_to_lists_payload(subscriber_ids, list_ids, status)
    if payload is None:
        return False

    resp = api_put(urls.subscriber_lists, timeout_config, json=payload)

    try:
        resp.raise_for_status()
    except httpx2.HTTPStatusError:
        return False

    return True


async def add_subscribers_to_lists_async(
    subscriber_ids: typing.Iterable[int],
    list_ids: typing.Iterable[int],
    timeout_config: Optional[httpx2.Timeout] = None,
    status: str = 'confirmed',
) -> bool:
    """
    Add a number of subscribers to a number of lists in a single bulk operation.

    The async twin of add_subscribers_to_lists(): await it. It takes the same arguments, returns the
    same result, and raises the same errors.

    Subscribers already on a target list have that subscription set to ``status`` as well, including ones
    that are ``unsubscribed``. So ``status='confirmed'`` resubscribes someone who had left a list.

    Args:
        subscriber_ids: An iterable of subscriber IDs to add. Duplicates are de-duplicated.
        list_ids: An iterable of target list IDs to subscribe them to. Duplicates are de-duplicated.
        timeout_config: Optional per-request timeout; defaults to 10 seconds.
        status: The subscription status to assign on the target lists, e.g. 'confirmed' or 'unconfirmed'.
            Defaults to 'confirmed'.

    Returns:
        True on success. False if either ID set is empty or contains only 0, or if the server responds with an
        error status.

    Raises:
        OperationNotAllowedError: If the base URL is not set or you are not logged in.

    Examples:
        >>> import listmonk
        >>> await listmonk.add_subscribers_to_lists_async([201, 202], [4, 6])
        True
    """
    require_login()

    payload = add_to_lists_payload(subscriber_ids, list_ids, status)
    if payload is None:
        return False

    resp = await api_put_async(urls.subscriber_lists, timeout_config, json=payload)

    try:
        resp.raise_for_status()
    except httpx2.HTTPStatusError:
        return False

    return True


def add_to_lists_payload(
    subscriber_ids: typing.Iterable[int], list_ids: typing.Iterable[int], status: str
) -> Optional[dict[str, Any]]:
    """The bulk request body, or None when there is nothing to add (either ID set empty or only 0)."""
    unique_subscriber_ids = set(subscriber_ids)
    unique_list_ids = set(list_ids)

    if not unique_subscriber_ids or unique_subscriber_ids.issubset({0}):
        return None

    if not unique_list_ids or unique_list_ids.issubset({0}):
        return None

    return {
        'ids': list(unique_subscriber_ids),
        'action': 'add',
        'target_list_ids': list(unique_list_ids),
        'status': status,
    }


# endregion

# region def update_subscriber(subscriber: models.Subscriber, add_to_lists: Optional[set[int]] = None, remove_from_lists: Optional[set[int]] = None, status: Optional[SubscriberStatuses] = None, timeout_config: Optional[httpx2.Timeout] = None) -> Optional[models.Subscriber]  # noqa: E501


def update_subscriber(
    subscriber: models.Subscriber,
    add_to_lists: Optional[set[int]] = None,
    remove_from_lists: Optional[set[int]] = None,
    status: Optional[SubscriberStatuses] = None,
    timeout_config: Optional[httpx2.Timeout] = None,
) -> Optional[models.Subscriber]:
    """
    Update many aspects of a subscriber: email and name, custom attribute data, list membership, and status.

    Final list membership is computed from the subscriber's existing lists minus ``remove_from_lists`` plus
    ``add_to_lists``. The subscriber keeps whatever global status they already have unless you pass ``status``;
    a disabled or blocklisted subscriber stays that way after a name or attribute change. You can enable,
    disable, or block a subscriber here, but if that is all you want to do there are dedicated, simpler
    functions (enable_subscriber, disable_subscriber, block_subscriber, unblock_subscriber).

    The update is sent with Listmonk's ``preconfirm_subscriptions`` set, which has two effects worth knowing:

    - Every ``unconfirmed`` subscription the subscriber has becomes ``confirmed``, even on an update that only
      changes a name or an attribute. A pending double opt-in is confirmed without the subscriber clicking
      the link.
    - ``unsubscribed`` subscriptions stay unsubscribed, including on lists passed in ``add_to_lists`` that the
      subscriber had left. To resubscribe someone, use add_subscribers_to_lists() with
      ``status='confirmed'``, or unblock_subscriber() after a block.

    Args:
        subscriber: The full subscriber object to update, with the changed fields already set. Must have a valid id.
        add_to_lists: List IDs to add this subscriber to. Defaults to None (treated as an empty set).
        remove_from_lists: List IDs to remove this subscriber from. Defaults to None (treated as an empty set).
        status: The subscriber's new status, one of SubscriberStatuses.enabled, .disabled, or .blocklisted.
            Defaults to None, which keeps the status already on ``subscriber`` (or ``enabled`` if the
            object carries no status at all).
        timeout_config: Optional per-request timeout; defaults to 10 seconds.

    Returns:
        The refreshed subscriber object fetched from the server after the update, or None if the subscriber
        can no longer be found.

    Raises:
        ValueError: If subscriber is None or has no id.
        OperationNotAllowedError: If the base URL is not set or you are not logged in.
        httpx2.HTTPStatusError: If the server responds with a 4xx or 5xx status.
        ValidationError: If the follow-up fetch returns an empty or invalid JSON response.

    Examples:
        >>> import listmonk
        >>> sub = listmonk.subscriber_by_email('some_user@talkpython.fm')
        >>> sub.name = 'Some User'
        >>> sub.attribs['rating'] = 7
        >>> sub = listmonk.update_subscriber(sub, add_to_lists={4}, remove_from_lists={5})
        >>> sub.attribs['rating']
        7
    """
    require_login()
    if subscriber is None or not subscriber.id:
        raise ValueError('Subscriber is required')

    payload = subscriber_update_payload(subscriber, add_to_lists, remove_from_lists, status)
    resp = api_put(urls.subscriber.format(subscriber_id=subscriber.id), timeout_config, json=payload)
    resp.raise_for_status()

    return subscriber_by_id(subscriber.id, timeout_config)


async def update_subscriber_async(
    subscriber: models.Subscriber,
    add_to_lists: Optional[set[int]] = None,
    remove_from_lists: Optional[set[int]] = None,
    status: Optional[SubscriberStatuses] = None,
    timeout_config: Optional[httpx2.Timeout] = None,
) -> Optional[models.Subscriber]:
    """
    Update many aspects of a subscriber: email and name, custom attribute data, list membership, and status.

    The async twin of update_subscriber(): await it. It takes the same arguments, returns the
    same result, and raises the same errors.

    Final list membership is computed from the subscriber's existing lists minus ``remove_from_lists`` plus
    ``add_to_lists``. The subscriber keeps whatever global status they already have unless you pass ``status``;
    a disabled or blocklisted subscriber stays that way after a name or attribute change. You can enable,
    disable, or block a subscriber here, but if that is all you want to do there are dedicated, simpler
    functions (enable_subscriber_async, disable_subscriber_async, block_subscriber_async, unblock_subscriber_async).

    The update is sent with Listmonk's ``preconfirm_subscriptions`` set, which has two effects worth knowing:

    - Every ``unconfirmed`` subscription the subscriber has becomes ``confirmed``, even on an update that only
      changes a name or an attribute. A pending double opt-in is confirmed without the subscriber clicking
      the link.
    - ``unsubscribed`` subscriptions stay unsubscribed, including on lists passed in ``add_to_lists`` that the
      subscriber had left. To resubscribe someone, use add_subscribers_to_lists_async() with
      ``status='confirmed'``, or unblock_subscriber_async() after a block.

    Args:
        subscriber: The full subscriber object to update, with the changed fields already set. Must have a valid id.
        add_to_lists: List IDs to add this subscriber to. Defaults to None (treated as an empty set).
        remove_from_lists: List IDs to remove this subscriber from. Defaults to None (treated as an empty set).
        status: The subscriber's new status, one of SubscriberStatuses.enabled, .disabled, or .blocklisted.
            Defaults to None, which keeps the status already on ``subscriber`` (or ``enabled`` if the
            object carries no status at all).
        timeout_config: Optional per-request timeout; defaults to 10 seconds.

    Returns:
        The refreshed subscriber object fetched from the server after the update, or None if the subscriber
        can no longer be found.

    Raises:
        ValueError: If subscriber is None or has no id.
        OperationNotAllowedError: If the base URL is not set or you are not logged in.
        httpx2.HTTPStatusError: If the server responds with a 4xx or 5xx status.
        ValidationError: If the follow-up fetch returns an empty or invalid JSON response.

    Examples:
        >>> import listmonk
        >>> sub = await listmonk.subscriber_by_email_async('some_user@talkpython.fm')
        >>> sub.name = 'Some User'
        >>> sub.attribs['rating'] = 7
        >>> sub = await listmonk.update_subscriber_async(sub, add_to_lists={4}, remove_from_lists={5})
        >>> sub.attribs['rating']
        7
    """
    require_login()
    if subscriber is None or not subscriber.id:
        raise ValueError('Subscriber is required')

    payload = subscriber_update_payload(subscriber, add_to_lists, remove_from_lists, status)
    resp = await api_put_async(urls.subscriber.format(subscriber_id=subscriber.id), timeout_config, json=payload)
    resp.raise_for_status()

    return await subscriber_by_id_async(subscriber.id, timeout_config)


def subscriber_update_payload(
    subscriber: models.Subscriber,
    add_to_lists: Optional[set[int]],
    remove_from_lists: Optional[set[int]],
    status: Optional[SubscriberStatuses],
) -> dict[str, Any]:
    add_to_lists = add_to_lists or set()
    remove_from_lists = remove_from_lists or set()

    existing_lists = {int(lst['id']) for lst in subscriber.lists}
    final_lists = existing_lists - remove_from_lists
    final_lists.update(add_to_lists)

    if status is None:
        # Listmonk's PUT replaces the whole record, so re-send the status the caller already
        # has rather than silently re-enabling a disabled or blocklisted subscriber.
        status = SubscriberStatuses(subscriber.status) if subscriber.status else SubscriberStatuses.enabled

    update_model = models.CreateSubscriberModel(
        email=subscriber.email,
        name=subscriber.name,
        status=status,
        lists=list(final_lists),
        preconfirm_subscriptions=True,
        attribs=subscriber.attribs,
    )
    return update_model.model_dump()


# endregion

# region def disable_subscriber(subscriber: models.Subscriber, timeout_config: Optional[httpx2.Timeout] = None) -> Optional[models.Subscriber]  # noqa: E501


def disable_subscriber(
    subscriber: models.Subscriber, timeout_config: Optional[httpx2.Timeout] = None
) -> Optional[models.Subscriber]:
    """
    Set a subscriber's status to disabled, pausing their subscription so they will not receive campaigns.

    This is a convenience wrapper around update_subscriber that changes only the status.

    Args:
        subscriber: The subscriber to disable. Must have a valid id.
        timeout_config: Optional per-request timeout; defaults to 10 seconds.

    Returns:
        The refreshed subscriber object from the server, or None if the subscriber can no longer be found.

    Raises:
        ValueError: If subscriber is None or has no id.
        OperationNotAllowedError: If the base URL is not set or you are not logged in.
        httpx2.HTTPStatusError: If the server responds with a 4xx or 5xx status.
        ValidationError: If the follow-up fetch returns an empty or invalid JSON response.

    Examples:
        >>> import listmonk
        >>> sub = listmonk.subscriber_by_email('some_user@talkpython.fm')
        >>> listmonk.disable_subscriber(sub).status
        'disabled'
    """
    return update_subscriber(subscriber, status=SubscriberStatuses.disabled, timeout_config=timeout_config)


async def disable_subscriber_async(
    subscriber: models.Subscriber, timeout_config: Optional[httpx2.Timeout] = None
) -> Optional[models.Subscriber]:
    """
    Set a subscriber's status to disabled, pausing their subscription so they will not receive campaigns.

    The async twin of disable_subscriber(): await it. It takes the same arguments, returns the
    same result, and raises the same errors.

    This is a convenience wrapper around update_subscriber_async that changes only the status.

    Args:
        subscriber: The subscriber to disable. Must have a valid id.
        timeout_config: Optional per-request timeout; defaults to 10 seconds.

    Returns:
        The refreshed subscriber object from the server, or None if the subscriber can no longer be found.

    Raises:
        ValueError: If subscriber is None or has no id.
        OperationNotAllowedError: If the base URL is not set or you are not logged in.
        httpx2.HTTPStatusError: If the server responds with a 4xx or 5xx status.
        ValidationError: If the follow-up fetch returns an empty or invalid JSON response.

    Examples:
        >>> import listmonk
        >>> sub = await listmonk.subscriber_by_email_async('some_user@talkpython.fm')
        >>> (await listmonk.disable_subscriber_async(sub)).status
        'disabled'
    """
    return await update_subscriber_async(subscriber, status=SubscriberStatuses.disabled, timeout_config=timeout_config)


# endregion

# region def enable_subscriber(subscriber: models.Subscriber, timeout_config: Optional[httpx2.Timeout] = None) -> Optional[models.Subscriber]  # noqa: E501


def enable_subscriber(
    subscriber: models.Subscriber, timeout_config: Optional[httpx2.Timeout] = None
) -> Optional[models.Subscriber]:
    """
    Set a subscriber's global status to enabled.

    This is a convenience wrapper around update_subscriber that changes only the status. It does not
    resubscribe anyone: each list subscription keeps its own state. After block_subscriber() every subscription
    is ``unsubscribed``, so an enabled subscriber still receives nothing from those lists. Use
    unblock_subscriber() to enable the subscriber and confirm their lists in one call.

    Args:
        subscriber: The subscriber to enable. Must have a valid id.
        timeout_config: Optional per-request timeout; defaults to 10 seconds.

    Returns:
        The refreshed subscriber object from the server, or None if the subscriber can no longer be found.

    Raises:
        ValueError: If subscriber is None or has no id.
        OperationNotAllowedError: If the base URL is not set or you are not logged in.
        httpx2.HTTPStatusError: If the server responds with a 4xx or 5xx status.
        ValidationError: If the follow-up fetch returns an empty or invalid JSON response.

    Examples:
        >>> import listmonk
        >>> sub = listmonk.subscriber_by_email('some_user@talkpython.fm')
        >>> listmonk.enable_subscriber(sub).status
        'enabled'
    """
    return update_subscriber(subscriber, status=SubscriberStatuses.enabled, timeout_config=timeout_config)


async def enable_subscriber_async(
    subscriber: models.Subscriber, timeout_config: Optional[httpx2.Timeout] = None
) -> Optional[models.Subscriber]:
    """
    Set a subscriber's global status to enabled.

    The async twin of enable_subscriber(): await it. It takes the same arguments, returns the
    same result, and raises the same errors.

    This is a convenience wrapper around update_subscriber_async that changes only the status. It does not
    resubscribe anyone: each list subscription keeps its own state. After block_subscriber_async() every subscription
    is ``unsubscribed``, so an enabled subscriber still receives nothing from those lists. Use
    unblock_subscriber_async() to enable the subscriber and confirm their lists in one call.

    Args:
        subscriber: The subscriber to enable. Must have a valid id.
        timeout_config: Optional per-request timeout; defaults to 10 seconds.

    Returns:
        The refreshed subscriber object from the server, or None if the subscriber can no longer be found.

    Raises:
        ValueError: If subscriber is None or has no id.
        OperationNotAllowedError: If the base URL is not set or you are not logged in.
        httpx2.HTTPStatusError: If the server responds with a 4xx or 5xx status.
        ValidationError: If the follow-up fetch returns an empty or invalid JSON response.

    Examples:
        >>> import listmonk
        >>> sub = await listmonk.subscriber_by_email_async('some_user@talkpython.fm')
        >>> (await listmonk.enable_subscriber_async(sub)).status
        'enabled'
    """
    return await update_subscriber_async(subscriber, status=SubscriberStatuses.enabled, timeout_config=timeout_config)


# endregion

# region def block_subscriber(subscriber: models.Subscriber, timeout_config: Optional[httpx2.Timeout] = None) -> Optional[models.Subscriber]  # noqa: E501


def block_subscriber(
    subscriber: models.Subscriber, timeout_config: Optional[httpx2.Timeout] = None
) -> Optional[models.Subscriber]:
    """
    Add a subscriber to the blocklist, effectively unsubscribing them so they will not receive any mail.

    This is a convenience wrapper around update_subscriber that sets the status to SubscriberStatuses.blocklisted.
    Listmonk also marks every one of the subscriber's list subscriptions ``unsubscribed``, so reversing a block
    takes more than enable_subscriber(); use unblock_subscriber(). Use delete_subscriber instead if you want to
    remove the subscriber record entirely.

    Args:
        subscriber: The subscriber to block/unsubscribe. Must have a valid id.
        timeout_config: Optional per-request timeout; defaults to 10 seconds.

    Returns:
        The refreshed subscriber object from the server, or None if the subscriber can no longer be found.

    Raises:
        ValueError: If subscriber is None or has no id.
        OperationNotAllowedError: If the base URL is not set or you are not logged in.
        httpx2.HTTPStatusError: If the server responds with a 4xx or 5xx status.
        ValidationError: If the follow-up fetch returns an empty or invalid JSON response.

    Examples:
        >>> import listmonk
        >>> sub = listmonk.subscriber_by_email('some_user@talkpython.fm')
        >>> listmonk.block_subscriber(sub).status
        'blocklisted'
    """
    return update_subscriber(subscriber, status=SubscriberStatuses.blocklisted, timeout_config=timeout_config)


async def block_subscriber_async(
    subscriber: models.Subscriber, timeout_config: Optional[httpx2.Timeout] = None
) -> Optional[models.Subscriber]:
    """
    Add a subscriber to the blocklist, effectively unsubscribing them so they will not receive any mail.

    The async twin of block_subscriber(): await it. It takes the same arguments, returns the
    same result, and raises the same errors.

    This is a convenience wrapper around update_subscriber_async that sets the status to
    SubscriberStatuses.blocklisted. Listmonk also marks every one of the subscriber's list subscriptions
    ``unsubscribed``, so reversing a block takes more than enable_subscriber_async(); use
    unblock_subscriber_async(). Use delete_subscriber_async instead if you want to remove the subscriber
    record entirely.

    Args:
        subscriber: The subscriber to block/unsubscribe. Must have a valid id.
        timeout_config: Optional per-request timeout; defaults to 10 seconds.

    Returns:
        The refreshed subscriber object from the server, or None if the subscriber can no longer be found.

    Raises:
        ValueError: If subscriber is None or has no id.
        OperationNotAllowedError: If the base URL is not set or you are not logged in.
        httpx2.HTTPStatusError: If the server responds with a 4xx or 5xx status.
        ValidationError: If the follow-up fetch returns an empty or invalid JSON response.

    Examples:
        >>> import listmonk
        >>> sub = await listmonk.subscriber_by_email_async('some_user@talkpython.fm')
        >>> (await listmonk.block_subscriber_async(sub)).status
        'blocklisted'
    """
    return await update_subscriber_async(
        subscriber, status=SubscriberStatuses.blocklisted, timeout_config=timeout_config
    )


# endregion

# region def unblock_subscriber(subscriber: models.Subscriber, list_ids: Optional[typing.Iterable[int]] = None, timeout_config: Optional[httpx2.Timeout] = None) -> Optional[models.Subscriber]  # noqa: E501


def unblock_subscriber(
    subscriber: models.Subscriber,
    list_ids: Optional[typing.Iterable[int]] = None,
    timeout_config: Optional[httpx2.Timeout] = None,
) -> Optional[models.Subscriber]:
    """
    Reverse block_subscriber(): enable the subscriber and confirm their list subscriptions.

    Blocking a subscriber marks every one of their subscriptions ``unsubscribed``, and enable_subscriber() alone
    leaves them that way, so the subscriber would be enabled but receive nothing. This sets the status to
    enabled and then confirms the subscriber on ``list_ids`` with add_subscribers_to_lists(), which
    resubscribes them on lists they had left and subscribes them to any they were not on.

    Args:
        subscriber: The subscriber to unblock. Must have a valid id.
        list_ids: The list IDs to confirm the subscriber on. Defaults to None, which means every list on
            ``subscriber.lists``; pass an empty iterable to only change the status.
        timeout_config: Optional per-request timeout; defaults to 10 seconds.

    Returns:
        The refreshed subscriber object from the server, or None if the subscriber can no longer be found.
        Check each entry's ``subscription_status`` in ``lists`` to confirm the result: if the list update is
        refused, the subscriber is still enabled but those subscriptions are unchanged.

    Raises:
        ValueError: If subscriber is None or has no id.
        OperationNotAllowedError: If the base URL is not set or you are not logged in.
        httpx2.HTTPStatusError: If the status update is refused with a 4xx or 5xx status.
        ValidationError: If the follow-up fetch returns an empty or invalid JSON response.

    Examples:
        >>> import listmonk
        >>> sub = listmonk.subscriber_by_id(201)
        >>> sub = listmonk.unblock_subscriber(sub)
        >>> sub.status, {lst['subscription_status'] for lst in sub.lists}
        ('enabled', {'confirmed'})
    """
    if subscriber is None or not subscriber.id:
        raise ValueError('Subscriber is required')

    target_lists = set(list_ids) if list_ids is not None else {int(lst['id']) for lst in subscriber.lists}

    enabled = update_subscriber(subscriber, status=SubscriberStatuses.enabled, timeout_config=timeout_config)
    if enabled is None:
        return None

    if target_lists:
        add_subscribers_to_lists([subscriber.id], target_lists, timeout_config, status='confirmed')

    return subscriber_by_id(subscriber.id, timeout_config)


async def unblock_subscriber_async(
    subscriber: models.Subscriber,
    list_ids: Optional[typing.Iterable[int]] = None,
    timeout_config: Optional[httpx2.Timeout] = None,
) -> Optional[models.Subscriber]:
    """
    Reverse block_subscriber_async(): enable the subscriber and confirm their list subscriptions.

    The async twin of unblock_subscriber(): await it. It takes the same arguments, returns the
    same result, and raises the same errors.

    Blocking a subscriber marks every one of their subscriptions ``unsubscribed``, and enable_subscriber_async() alone
    leaves them that way, so the subscriber would be enabled but receive nothing. This sets the status to
    enabled and then confirms the subscriber on ``list_ids`` with add_subscribers_to_lists_async(), which
    resubscribes them on lists they had left and subscribes them to any they were not on.

    Args:
        subscriber: The subscriber to unblock. Must have a valid id.
        list_ids: The list IDs to confirm the subscriber on. Defaults to None, which means every list on
            ``subscriber.lists``; pass an empty iterable to only change the status.
        timeout_config: Optional per-request timeout; defaults to 10 seconds.

    Returns:
        The refreshed subscriber object from the server, or None if the subscriber can no longer be found.
        Check each entry's ``subscription_status`` in ``lists`` to confirm the result: if the list update is
        refused, the subscriber is still enabled but those subscriptions are unchanged.

    Raises:
        ValueError: If subscriber is None or has no id.
        OperationNotAllowedError: If the base URL is not set or you are not logged in.
        httpx2.HTTPStatusError: If the status update is refused with a 4xx or 5xx status.
        ValidationError: If the follow-up fetch returns an empty or invalid JSON response.

    Examples:
        >>> import listmonk
        >>> sub = await listmonk.subscriber_by_id_async(201)
        >>> sub = await listmonk.unblock_subscriber_async(sub)
        >>> sub.status, {lst['subscription_status'] for lst in sub.lists}
        ('enabled', {'confirmed'})
    """
    if subscriber is None or not subscriber.id:
        raise ValueError('Subscriber is required')

    target_lists = set(list_ids) if list_ids is not None else {int(lst['id']) for lst in subscriber.lists}

    enabled = await update_subscriber_async(
        subscriber, status=SubscriberStatuses.enabled, timeout_config=timeout_config
    )
    if enabled is None:
        return None

    if target_lists:
        await add_subscribers_to_lists_async([subscriber.id], target_lists, timeout_config, status='confirmed')

    return await subscriber_by_id_async(subscriber.id, timeout_config)


# endregion

# region def send_transactional_email(subscriber_email: Union[str, list[str]], template_id: int, from_email: Optional[str] = None, template_data: Optional[dict[str, Any]] = None, messenger_channel: str = 'email', content_type: str = 'markdown', altbody: Optional[str] = None, attachments: Optional[list[Path]] = None, email_headers: Optional[list[dict[str, Optional[str]]]] = None, timeout_config: Optional[httpx2.Timeout] = None, subscriber_mode: Optional[Literal['default', 'fallback', 'external']] = None) -> bool  # noqa: E501


def send_transactional_email(
    subscriber_email: Union[str, list[str]],
    template_id: int,
    from_email: Optional[str] = None,
    template_data: Optional[dict[str, Any]] = None,
    messenger_channel: str = 'email',
    content_type: str = 'markdown',
    altbody: Optional[str] = None,
    attachments: Optional[list[Path]] = None,
    email_headers: Optional[list[dict[str, Optional[str]]]] = None,
    timeout_config: Optional[httpx2.Timeout] = None,
    subscriber_mode: Optional[Literal['default', 'fallback', 'external']] = None,
) -> bool:
    """
    Send a transactional email through Listmonk to one or more recipients.

    By default the recipient must already be a subscriber on at least one list
    (see subscriber_mode to relax this). Delivery errors may surface in the logs
    section of your Listmonk dashboard rather than as exceptions here. Recipient
    addresses are lowercased and stripped before sending.

    Args:
        subscriber_email: The recipient's email address, or a list of addresses to
            send to several recipients in one call. By default each recipient must
            already be a subscriber of some list on your server; see subscriber_mode
            to relax that. Addresses are lowercased and stripped.
        template_id: The ID of the template to render. Required. Must be a 'tx'
            (transactional) template, not a campaign template.
        from_email: The From address. Omit to use the default address at your
            sending provider.
        template_data: Merge parameters available in the template as {{ .Tx.Data.* }}.
            Defaults to an empty dict.
        messenger_channel: The delivery channel. Defaults to 'email'; use another
            configured channel (e.g. SMS) if available.
        content_type: The body format: 'html', 'markdown', or 'plain'.
            Defaults to 'markdown'.
        altbody: Optional alternate plain-text body for multipart HTML emails.
        attachments: Optional list of pathlib.Path objects pointing to files to
            attach. Each path must exist and be a file.
        email_headers: Optional list of custom headers, each a single-entry dict,
            e.g. [{'X-Custom': 'value'}].
        timeout_config: Optional per-request timeout; defaults to 10 seconds.
        subscriber_mode: How the server resolves each recipient, on Listmonk
            servers that support it. One of 'default', 'fallback', or 'external'.
            Omit it (None) and the field is left off the request entirely, so the
            server keeps its own default behavior of requiring a subscriber.
            'fallback' looks the recipient up but sends anyway if not found.
            'external' skips the lookup, so you can send to non-subscribers. In
            'external' mode, and in 'fallback' mode for a recipient who is not a
            subscriber, subscriber fields other than the email are unavailable in
            templates; use {{ .Tx.Data.* }} instead.

    Returns:
        True if the server accepted the send, False otherwise.

    Raises:
        ValueError: If no recipient is given, or if a recipient list is empty or
            contains only blank addresses.
        ListmonkFileNotFoundError: If any attachment path does not exist or is not a file.
        OperationNotAllowedError: If the base URL has not been set or you have not logged in.
        httpx2.HTTPStatusError: If the server responds with a 4xx or 5xx status.
        ValidationError: If the response is empty or is not valid JSON.

    Examples:
        >>> import listmonk
        >>> listmonk.send_transactional_email(
        ...     subscriber_email='person@example.com',
        ...     template_id=3,
        ...     template_data={'name': 'Sam'},
        ... )
        True

        Send to several people who need not be subscribers:

        >>> listmonk.send_transactional_email(
        ...     ['one@example.com', 'two@example.com'],
        ...     template_id=3,
        ...     subscriber_mode='external',
        ... )
        True
    """
    require_login()
    request = transactional_request(
        subscriber_email,
        template_id,
        from_email,
        template_data,
        messenger_channel,
        content_type,
        altbody,
        attachments,
        email_headers,
        subscriber_mode,
    )
    resp = api_post(urls.send_tx, timeout_config, **request)
    return bool(parsed_json(resp).get('data'))


async def send_transactional_email_async(
    subscriber_email: Union[str, list[str]],
    template_id: int,
    from_email: Optional[str] = None,
    template_data: Optional[dict[str, Any]] = None,
    messenger_channel: str = 'email',
    content_type: str = 'markdown',
    altbody: Optional[str] = None,
    attachments: Optional[list[Path]] = None,
    email_headers: Optional[list[dict[str, Optional[str]]]] = None,
    timeout_config: Optional[httpx2.Timeout] = None,
    subscriber_mode: Optional[Literal['default', 'fallback', 'external']] = None,
) -> bool:
    """
    Send a transactional email through Listmonk to one or more recipients.

    The async twin of send_transactional_email(): await it. It takes the same arguments, returns the
    same result, and raises the same errors.

    By default the recipient must already be a subscriber on at least one list
    (see subscriber_mode to relax this). Delivery errors may surface in the logs
    section of your Listmonk dashboard rather than as exceptions here. Recipient
    addresses are lowercased and stripped before sending.

    Args:
        subscriber_email: The recipient's email address, or a list of addresses to
            send to several recipients in one call. By default each recipient must
            already be a subscriber of some list on your server; see subscriber_mode
            to relax that. Addresses are lowercased and stripped.
        template_id: The ID of the template to render. Required. Must be a 'tx'
            (transactional) template, not a campaign template.
        from_email: The From address. Omit to use the default address at your
            sending provider.
        template_data: Merge parameters available in the template as {{ .Tx.Data.* }}.
            Defaults to an empty dict.
        messenger_channel: The delivery channel. Defaults to 'email'; use another
            configured channel (e.g. SMS) if available.
        content_type: The body format: 'html', 'markdown', or 'plain'.
            Defaults to 'markdown'.
        altbody: Optional alternate plain-text body for multipart HTML emails.
        attachments: Optional list of pathlib.Path objects pointing to files to
            attach. Each path must exist and be a file.
        email_headers: Optional list of custom headers, each a single-entry dict,
            e.g. [{'X-Custom': 'value'}].
        timeout_config: Optional per-request timeout; defaults to 10 seconds.
        subscriber_mode: How the server resolves each recipient, on Listmonk
            servers that support it. One of 'default', 'fallback', or 'external'.
            Omit it (None) and the field is left off the request entirely, so the
            server keeps its own default behavior of requiring a subscriber.
            'fallback' looks the recipient up but sends anyway if not found.
            'external' skips the lookup, so you can send to non-subscribers. In
            'external' mode, and in 'fallback' mode for a recipient who is not a
            subscriber, subscriber fields other than the email are unavailable in
            templates; use {{ .Tx.Data.* }} instead.

    Returns:
        True if the server accepted the send, False otherwise.

    Raises:
        ValueError: If no recipient is given, or if a recipient list is empty or
            contains only blank addresses.
        ListmonkFileNotFoundError: If any attachment path does not exist or is not a file.
        OperationNotAllowedError: If the base URL has not been set or you have not logged in.
        httpx2.HTTPStatusError: If the server responds with a 4xx or 5xx status.
        ValidationError: If the response is empty or is not valid JSON.

    Examples:
        >>> import listmonk
        >>> await listmonk.send_transactional_email_async(
        ...     subscriber_email='person@example.com',
        ...     template_id=3,
        ...     template_data={'name': 'Sam'},
        ... )
        True

        Send to several people who need not be subscribers:

        >>> await listmonk.send_transactional_email_async(
        ...     ['one@example.com', 'two@example.com'],
        ...     template_id=3,
        ...     subscriber_mode='external',
        ... )
        True
    """
    require_login()
    request = transactional_request(
        subscriber_email,
        template_id,
        from_email,
        template_data,
        messenger_channel,
        content_type,
        altbody,
        attachments,
        email_headers,
        subscriber_mode,
    )
    resp = await api_post_async(urls.send_tx, timeout_config, **request)
    return bool(parsed_json(resp).get('data'))


def transactional_request(
    subscriber_email: Union[str, list[str]],
    template_id: int,
    from_email: Optional[str],
    template_data: Optional[dict[str, Any]],
    messenger_channel: str,
    content_type: str,
    altbody: Optional[str],
    attachments: Optional[list[Path]],
    email_headers: Optional[list[dict[str, Optional[str]]]],
    subscriber_mode: Optional[Literal['default', 'fallback', 'external']],
) -> dict[str, Any]:
    """The keyword arguments for api_post(): a JSON body, or a multipart form when there are attachments."""
    # A single address and a list of them map to two different server fields, which
    # the API rejects if sent together, so one parameter accepting either keeps the
    # two mutually exclusive by construction.
    recipients: dict[str, Any] = {}
    if isinstance(subscriber_email, str):
        if subscriber_email.strip():
            recipients['subscriber_email'] = subscriber_email.lower().strip()
    else:
        addresses = [e.lower().strip() for e in subscriber_email if e and e.strip()]
        if addresses:
            recipients['subscriber_emails'] = addresses

    if not recipients:
        raise ValueError('Email is required')

    if attachments is not None:
        for attachment in attachments:
            if not attachment.exists() or not attachment.is_file():
                raise ListmonkFileNotFoundError(f'Attachment {attachment} does not exist')

    body_data = {
        'template_id': template_id,
        'data': template_data or {},
        'messenger': messenger_channel,
        'content_type': content_type,
        'headers': email_headers or [],
    }

    body_data.update(recipients)

    if from_email is not None:
        body_data['from_email'] = from_email

    if altbody is not None:
        body_data['altbody'] = altbody

    if subscriber_mode is not None:
        body_data['subscriber_mode'] = subscriber_mode

    if attachments:
        # Bytes rather than open file objects, so nothing is left open after the request.
        files = [('file', (attachment.name, attachment.read_bytes())) for attachment in attachments]
        # With attachments, Listmonk reads the message from a form field named 'data':
        # https://listmonk.app/docs/apis/transactional/#file-attachments
        data = {'data': json.dumps(body_data, ensure_ascii=False).encode('utf-8')}
        return {'data': data, 'files': files, 'headers': multipart_headers()}

    return {'json': body_data}


# endregion

# region def upload_media(file: Path | bytes, filename: Optional[str] = None, timeout_config: Optional[httpx2.Timeout] = None) -> models.Media  # noqa: E501


def upload_media(
    file: Path | bytes,
    filename: Optional[str] = None,
    timeout_config: Optional[httpx2.Timeout] = None,
) -> models.Media:
    """
    Upload a file to the Listmonk media library.

    The returned Media object's ``id`` can be passed to ``create_campaign()`` or
    ``update_campaign()`` via ``media_ids`` to attach the file to a campaign.

    Args:
        file: A Path to a file on disk, or the raw bytes of the file content.
        filename: The name to store the file under. Required when ``file`` is bytes;
            when ``file`` is a Path it defaults to the path's file name.
        timeout_config: Optional per-request timeout; defaults to 10 seconds.

    Returns:
        A Media object describing the uploaded file, including its ``id``.

    Raises:
        ListmonkFileNotFoundError: If ``file`` is a Path that does not point to an existing file.
        ValueError: If ``file`` is bytes and ``filename`` is not provided.
        TypeError: If ``file`` is neither a Path nor bytes.
        OperationNotAllowedError: If the base URL is not set or you have not logged in.
        httpx2.HTTPStatusError: If the server responds with a 4xx or 5xx status.
        ValidationError: If the server returns an empty body or invalid JSON.

    Examples:
        >>> import listmonk
        >>> from pathlib import Path
        >>> media = listmonk.upload_media(Path('/path/to/chart.png'))
        >>> campaign = listmonk.create_campaign('Report', 'This month in numbers', media_ids=[media.id])
    """
    require_login()

    upload = media_upload(file, filename)
    resp = api_post(urls.media, timeout_config, files=[('file', upload)], headers=multipart_headers())
    return models.Media(**parsed_json(resp)['data'])


async def upload_media_async(
    file: Path | bytes,
    filename: Optional[str] = None,
    timeout_config: Optional[httpx2.Timeout] = None,
) -> models.Media:
    """
    Upload a file to the Listmonk media library.

    The async twin of upload_media(): await it. It takes the same arguments, returns the
    same result, and raises the same errors.

    The returned Media object's ``id`` can be passed to ``create_campaign_async()`` or
    ``update_campaign_async()`` via ``media_ids`` to attach the file to a campaign.

    Args:
        file: A Path to a file on disk, or the raw bytes of the file content.
        filename: The name to store the file under. Required when ``file`` is bytes;
            when ``file`` is a Path it defaults to the path's file name.
        timeout_config: Optional per-request timeout; defaults to 10 seconds.

    Returns:
        A Media object describing the uploaded file, including its ``id``.

    Raises:
        ListmonkFileNotFoundError: If ``file`` is a Path that does not point to an existing file.
        ValueError: If ``file`` is bytes and ``filename`` is not provided.
        TypeError: If ``file`` is neither a Path nor bytes.
        OperationNotAllowedError: If the base URL is not set or you have not logged in.
        httpx2.HTTPStatusError: If the server responds with a 4xx or 5xx status.
        ValidationError: If the server returns an empty body or invalid JSON.

    Examples:
        >>> import listmonk
        >>> from pathlib import Path
        >>> media = await listmonk.upload_media_async(Path('/path/to/chart.png'))
        >>> campaign = await listmonk.create_campaign_async('Report', 'This month in numbers', media_ids=[media.id])
    """
    require_login()

    upload = media_upload(file, filename)
    resp = await api_post_async(urls.media, timeout_config, files=[('file', upload)], headers=multipart_headers())
    return models.Media(**parsed_json(resp)['data'])


def media_upload(file: Path | bytes, filename: Optional[str]) -> tuple[str, bytes]:
    """The (filename, content) pair for the multipart upload."""
    if isinstance(file, Path):
        if not file.exists() or not file.is_file():
            raise ListmonkFileNotFoundError(f'File {file} does not exist')
        return filename or file.name, file.read_bytes()

    if isinstance(file, bytes):
        if not filename:
            raise ValueError('filename is required when file is bytes')
        return filename, file

    raise TypeError(f'file must be a Path or bytes, got {type(file).__name__}')


# endregion

# region def is_healthy(timeout_config: Optional[httpx2.Timeout] = None) -> bool


def is_healthy(timeout_config: Optional[httpx2.Timeout] = None) -> bool:
    """
    Check whether the server is reachable and the stored credentials are valid.

    Issues an authenticated GET to the Listmonk health endpoint using the
    cached username and password. This call is defensive: any failure—the URL
    base not being set, not being logged in, a network error, a non-2xx
    response, or an unparseable body—is caught and reported as False, so it
    never raises.

    Args:
        timeout_config: Optional per-request timeout; defaults to 10 seconds.

    Returns:
        True if the server responded healthy with valid credentials, False
        otherwise.

    Examples:
        >>> import listmonk
        >>> listmonk.is_healthy()
        True
    """
    # noinspection PyBroadException
    try:
        require_login()
        resp = api_get(urls.health, timeout_config)
        data = parsed_json(resp)
        return bool(data.get('data', False))
    except Exception:
        return False


async def is_healthy_async(timeout_config: Optional[httpx2.Timeout] = None) -> bool:
    """
    Check whether the server is reachable and the stored credentials are valid.

    The async twin of is_healthy(): await it. It takes the same arguments, returns the
    same result, and raises the same errors.

    Issues an authenticated GET to the Listmonk health endpoint using the
    cached username and password. This call is defensive: any failure—the URL
    base not being set, not being logged in, a network error, a non-2xx
    response, or an unparseable body—is caught and reported as False, so it
    never raises.

    Args:
        timeout_config: Optional per-request timeout; defaults to 10 seconds.

    Returns:
        True if the server responded healthy with valid credentials, False
        otherwise.

    Examples:
        >>> import listmonk
        >>> await listmonk.is_healthy_async()
        True
    """
    # noinspection PyBroadException
    try:
        require_login()
        resp = await api_get_async(urls.health, timeout_config)
        data = parsed_json(resp)
        return bool(data.get('data', False))
    except Exception:
        return False


# endregion

# region def verify_login(timeout_config: Optional[httpx2.Timeout] = None) -> bool


def verify_login(timeout_config: Optional[httpx2.Timeout] = None) -> bool:
    """
    Verify that the stored login credentials are still valid at the server.

    This is a thin alias for is_healthy(): it issues an authenticated request
    to the server's health endpoint using the cached credentials. Any error
    (not logged in, network failure, rejected credentials) is reported as
    False rather than raised.

    Args:
        timeout_config: Optional per-request timeout; defaults to 10 seconds.

    Returns:
        True if the stored credentials are still valid, False otherwise.

    Examples:
        >>> import listmonk
        >>> listmonk.verify_login()
        True
    """
    return is_healthy(timeout_config=timeout_config)


async def verify_login_async(timeout_config: Optional[httpx2.Timeout] = None) -> bool:
    """
    Verify that the stored login credentials are still valid at the server.

    The async twin of verify_login(): await it. It takes the same arguments, returns the
    same result, and raises the same errors.

    This is a thin alias for is_healthy_async(): it issues an authenticated request
    to the server's health endpoint using the cached credentials. Any error
    (not logged in, network failure, rejected credentials) is reported as
    False rather than raised.

    Args:
        timeout_config: Optional per-request timeout; defaults to 10 seconds.

    Returns:
        True if the stored credentials are still valid, False otherwise.

    Examples:
        >>> import listmonk
        >>> await listmonk.verify_login_async()
        True
    """
    return await is_healthy_async(timeout_config=timeout_config)


# endregion

# region def campaigns(timeout_config: Optional[httpx2.Timeout] = None, *, query: Optional[str] = None, statuses: Optional[typing.Iterable[models.CampaignStatuses]] = None, tags: Optional[typing.Iterable[str]] = None, include_body: bool = True) -> list[models.Campaign]  # noqa: E501


def campaigns(
    timeout_config: Optional[httpx2.Timeout] = None,
    *,
    query: Optional[str] = None,
    statuses: Optional[typing.Iterable[models.CampaignStatuses]] = None,
    tags: Optional[typing.Iterable[str]] = None,
    include_body: bool = True,
) -> list[models.Campaign]:
    """
    Get the campaigns on the server, optionally filtered on the server side.

    Fetches every matching campaign in a single request (the server is asked
    for up to one million results per page), so no pagination is required.
    With no filters this returns every campaign, bodies included.

    The filters run on the Listmonk server, so on an instance with many
    campaigns they shrink the download to just what you asked for. Different
    filters combine with AND; the values inside ``statuses`` or ``tags``
    combine with OR.

    ``query`` is a **search, not an exact match**: Listmonk does a full-text
    and substring search over campaign names and subjects, so ``'pb509'`` also
    finds ``'pb5090'`` and any campaign whose subject contains ``pb509``. To
    find a campaign by its exact name, filter the results yourself (see
    Examples). Campaign names are not unique in Listmonk, so expect zero, one,
    or several matches.

    Args:
        timeout_config: Optional per-request timeout; defaults to 10 seconds.
        query: Optional search text matched against campaign names and subjects
            (full-text and substring, not exact). Defaults to None (no search).
        statuses: Optional campaign statuses to keep, e.g.
            ``[CampaignStatuses.draft, CampaignStatuses.scheduled]``. A campaign
            in any of them is returned. Defaults to None (any status).
        tags: Optional tags to keep, e.g. ``['newsletter']``. Defaults to None
            (any tags).
        include_body: When False, the server leaves the campaign bodies out of
            the response, which makes the download much smaller. ``body`` and
            ``altbody`` on the returned campaigns are then empty (``None`` or
            ``''``), so don't pass such a campaign to update_campaign(), which
            would save the empty body; fetch it with campaign_by_id() first.
            Defaults to True.

    Returns:
        A list of Campaign objects matching every filter given. Returns an
        empty list if nothing matches or the instance has no campaigns.

    Raises:
        TypeError: If ``statuses`` or ``tags`` is a single string rather than
            a collection of them.
        ValueError: If a value in ``statuses`` is not a valid campaign status.
        OperationNotAllowedError: If the base URL is not set or you have not logged in.
        httpx2.HTTPStatusError: If the server responds with a 4xx or 5xx status.
        ValidationError: If the server returns an empty body or invalid JSON.

    Examples:
        >>> import listmonk
        >>> from listmonk.models import CampaignStatuses
        >>> for campaign in listmonk.campaigns():
        ...     print(campaign.id, campaign.status, campaign.subject)
        7 draft Our June Update
        >>> drafts = listmonk.campaigns(statuses=[CampaignStatuses.draft], include_body=False)
        >>> found = listmonk.campaigns(query='June Newsletter', include_body=False)
        >>> matches = [c for c in found if c.name == 'June Newsletter']
        >>> [c.id for c in matches]
        [7]
    """
    require_login()

    resp = api_get(campaigns_path(query, statuses, tags, include_body), timeout_config)
    data = parsed_json(resp)
    return [models.Campaign(**d) for d in data.get('data', {}).get('results', [])]


async def campaigns_async(
    timeout_config: Optional[httpx2.Timeout] = None,
    *,
    query: Optional[str] = None,
    statuses: Optional[typing.Iterable[models.CampaignStatuses]] = None,
    tags: Optional[typing.Iterable[str]] = None,
    include_body: bool = True,
) -> list[models.Campaign]:
    """
    Get the campaigns on the server, optionally filtered on the server side.

    The async twin of campaigns(): await it. It takes the same arguments, returns the
    same result, and raises the same errors.

    Fetches every matching campaign in a single request (the server is asked
    for up to one million results per page), so no pagination is required.
    With no filters this returns every campaign, bodies included.

    The filters run on the Listmonk server, so on an instance with many
    campaigns they shrink the download to just what you asked for. Different
    filters combine with AND; the values inside ``statuses`` or ``tags``
    combine with OR.

    ``query`` is a **search, not an exact match**: Listmonk does a full-text
    and substring search over campaign names and subjects, so ``'pb509'`` also
    finds ``'pb5090'`` and any campaign whose subject contains ``pb509``. To
    find a campaign by its exact name, filter the results yourself (see
    Examples). Campaign names are not unique in Listmonk, so expect zero, one,
    or several matches.

    Args:
        timeout_config: Optional per-request timeout; defaults to 10 seconds.
        query: Optional search text matched against campaign names and subjects
            (full-text and substring, not exact). Defaults to None (no search).
        statuses: Optional campaign statuses to keep, e.g.
            ``[CampaignStatuses.draft, CampaignStatuses.scheduled]``. A campaign
            in any of them is returned. Defaults to None (any status).
        tags: Optional tags to keep, e.g. ``['newsletter']``. Defaults to None
            (any tags).
        include_body: When False, the server leaves the campaign bodies out of
            the response, which makes the download much smaller. ``body`` and
            ``altbody`` on the returned campaigns are then empty (``None`` or
            ``''``), so don't pass such a campaign to update_campaign_async(), which
            would save the empty body; fetch it with campaign_by_id_async() first.
            Defaults to True.

    Returns:
        A list of Campaign objects matching every filter given. Returns an
        empty list if nothing matches or the instance has no campaigns.

    Raises:
        TypeError: If ``statuses`` or ``tags`` is a single string rather than
            a collection of them.
        ValueError: If a value in ``statuses`` is not a valid campaign status.
        OperationNotAllowedError: If the base URL is not set or you have not logged in.
        httpx2.HTTPStatusError: If the server responds with a 4xx or 5xx status.
        ValidationError: If the server returns an empty body or invalid JSON.

    Examples:
        >>> import listmonk
        >>> from listmonk.models import CampaignStatuses
        >>> for campaign in await listmonk.campaigns_async():
        ...     print(campaign.id, campaign.status, campaign.subject)
        7 draft Our June Update
        >>> drafts = await listmonk.campaigns_async(statuses=[CampaignStatuses.draft], include_body=False)
        >>> found = await listmonk.campaigns_async(query='June Newsletter', include_body=False)
        >>> matches = [c for c in found if c.name == 'June Newsletter']
        >>> [c.id for c in matches]
        [7]
    """
    require_login()

    resp = await api_get_async(campaigns_path(query, statuses, tags, include_body), timeout_config)
    data = parsed_json(resp)
    return [models.Campaign(**d) for d in data.get('data', {}).get('results', [])]


def campaigns_path(
    query: Optional[str],
    statuses: Optional[typing.Iterable[models.CampaignStatuses]],
    tags: Optional[typing.Iterable[str]],
    include_body: bool,
) -> str:
    params: dict[str, Any] = {'page': 1, 'per_page': 1000000}
    if query:
        params['query'] = query
    if statuses is not None:
        if isinstance(statuses, str):
            raise TypeError('statuses must be a collection of CampaignStatuses, not a single status')
        status_values = [models.CampaignStatuses(s).value for s in statuses]
        if status_values:
            params['status'] = status_values
    if tags is not None:
        if isinstance(tags, str):
            raise TypeError('tags must be a collection of strings, not a single string')
        tag_values = list(tags)
        if tag_values:
            params['tags'] = tag_values
    if not include_body:
        params['no_body'] = 'true'

    return f'{urls.campaigns}?{urllib.parse.urlencode(params, doseq=True)}'


# endregion

# region def campaign_admin_url(campaign_id: int) -> str


def campaign_admin_url(campaign_id: int) -> str:
    """
    Build the link to a campaign's page in the Listmonk admin UI.

    This is a pure helper: it makes no network call and does not check that
    the campaign exists. It needs only the base URL from set_url_base(), not a
    login, so it works before (or without) logging in.

    Args:
        campaign_id: The campaign's numeric ID, e.g. 183. Must be a positive int.

    Returns:
        The absolute admin URL, e.g. ``'https://listmonk.example.com/admin/campaigns/183'``.

    Raises:
        ValueError: If ``campaign_id`` is not a positive int (a ``bool`` is refused too).
        OperationNotAllowedError: If the base URL has not been set.

    Examples:
        >>> import listmonk
        >>> listmonk.set_url_base('https://listmonk.example.com')
        >>> listmonk.campaign_admin_url(183)
        'https://listmonk.example.com/admin/campaigns/183'
    """
    if isinstance(campaign_id, bool) or not isinstance(campaign_id, int) or campaign_id <= 0:
        raise ValueError(f'campaign_id must be a positive int, got {campaign_id!r}')
    # Not require_login(): it also demands a login, and building a link needs none.
    if not url_base:
        raise OperationNotAllowedError('URL Base must be set to proceed.')

    return f'{url_base}{urls.admin_campaign.format(campaign_id=campaign_id)}'


# endregion

# region def campaign_by_id(campaign_id: int, timeout_config: Optional[httpx2.Timeout] = None) -> Optional[models.Campaign]  # noqa: E501


def campaign_by_id(campaign_id: int, timeout_config: Optional[httpx2.Timeout] = None) -> Optional[models.Campaign]:
    """
    Get the full details of a campaign with the given ID.

    Args:
        campaign_id: The numeric ID of the campaign to fetch, e.g. 7.
        timeout_config: Optional per-request timeout; defaults to 10 seconds.

    Returns:
        A Campaign object with the full details of the campaign, or None if no
        campaign has that ID (Listmonk answers an unknown ID with HTTP 400).

    Raises:
        OperationNotAllowedError: If the base URL is not set or you have not logged in.
        httpx2.HTTPStatusError: If the server responds with a 4xx or 5xx status other
            than the 400 it uses for an unknown ID.
        ValidationError: If the server returns an empty body or invalid JSON.

    Examples:
        >>> import listmonk
        >>> campaign = listmonk.campaign_by_id(7)
        >>> campaign.status if campaign else None
        'draft'
    """
    require_login()

    resp = api_get(urls.campaign_id.format(campaign_id=campaign_id), timeout_config)
    if resp.status_code == 400:
        return None

    data = parsed_json(resp)
    campaign_data = data.get('data', {})
    if not campaign_data:
        return None

    return models.Campaign(**campaign_data)


async def campaign_by_id_async(
    campaign_id: int, timeout_config: Optional[httpx2.Timeout] = None
) -> Optional[models.Campaign]:
    """
    Get the full details of a campaign with the given ID.

    The async twin of campaign_by_id(): await it. It takes the same arguments, returns the
    same result, and raises the same errors.

    Args:
        campaign_id: The numeric ID of the campaign to fetch, e.g. 7.
        timeout_config: Optional per-request timeout; defaults to 10 seconds.

    Returns:
        A Campaign object with the full details of the campaign, or None if no
        campaign has that ID (Listmonk answers an unknown ID with HTTP 400).

    Raises:
        OperationNotAllowedError: If the base URL is not set or you have not logged in.
        httpx2.HTTPStatusError: If the server responds with a 4xx or 5xx status other
            than the 400 it uses for an unknown ID.
        ValidationError: If the server returns an empty body or invalid JSON.

    Examples:
        >>> import listmonk
        >>> campaign = await listmonk.campaign_by_id_async(7)
        >>> campaign.status if campaign else None
        'draft'
    """
    require_login()

    resp = await api_get_async(urls.campaign_id.format(campaign_id=campaign_id), timeout_config)
    if resp.status_code == 400:
        return None

    data = parsed_json(resp)
    campaign_data = data.get('data', {})
    if not campaign_data:
        return None

    return models.Campaign(**campaign_data)


# endregion


# region def campaign_preview_by_id(campaign_id: int, timeout_config: Optional[httpx2.Timeout] = None) -> models.CampaignPreview  # noqa: E501


def campaign_preview_by_id(campaign_id: int, timeout_config: Optional[httpx2.Timeout] = None) -> models.CampaignPreview:
    """
    Get the rendered preview of a campaign with the given ID.

    Args:
        campaign_id: The numeric ID of the campaign to preview, e.g. 7.
        timeout_config: Optional per-request timeout; defaults to 10 seconds.

    Returns:
        A CampaignPreview object whose ``preview`` attribute holds the rendered
        HTML body returned by the server.

    Raises:
        OperationNotAllowedError: If the base URL is not set or you have not logged in.
        httpx2.HTTPStatusError: If the server responds with a 4xx or 5xx status.

    Examples:
        >>> import listmonk
        >>> listmonk.campaign_preview_by_id(7).preview[:15]
        '<!doctype html>'
    """
    require_login()

    resp = api_get(urls.campaign_id_preview.format(campaign_id=campaign_id), timeout_config)
    resp.raise_for_status()
    return models.CampaignPreview(preview=resp.text)


async def campaign_preview_by_id_async(
    campaign_id: int, timeout_config: Optional[httpx2.Timeout] = None
) -> models.CampaignPreview:
    """
    Get the rendered preview of a campaign with the given ID.

    The async twin of campaign_preview_by_id(): await it. It takes the same arguments, returns the
    same result, and raises the same errors.

    Args:
        campaign_id: The numeric ID of the campaign to preview, e.g. 7.
        timeout_config: Optional per-request timeout; defaults to 10 seconds.

    Returns:
        A CampaignPreview object whose ``preview`` attribute holds the rendered
        HTML body returned by the server.

    Raises:
        OperationNotAllowedError: If the base URL is not set or you have not logged in.
        httpx2.HTTPStatusError: If the server responds with a 4xx or 5xx status.

    Examples:
        >>> import listmonk
        >>> (await listmonk.campaign_preview_by_id_async(7)).preview[:15]
        '<!doctype html>'
    """
    require_login()

    resp = await api_get_async(urls.campaign_id_preview.format(campaign_id=campaign_id), timeout_config)
    resp.raise_for_status()
    return models.CampaignPreview(preview=resp.text)


# endregion

# region def create_campaign(...) -> models.Campaign


def create_campaign(
    name: str,
    subject: str,
    list_ids: Optional[set[int]] = None,
    from_email: Optional[str] = None,
    campaign_type: Optional[str] = None,
    content_type: Optional[str] = None,
    body: Optional[str] = None,
    alt_body: Optional[str] = None,
    send_at: Optional[datetime.datetime] = None,
    messenger: Optional[str] = None,
    template_id: Optional[int] = None,
    tags: Optional[list[str]] = None,
    headers: Optional[list[dict[str, Optional[str]]]] = None,
    media_ids: Optional[list[int]] = None,
    timeout_config: Optional[httpx2.Timeout] = None,
) -> models.Campaign:
    """
    Create a new campaign with the given parameters.

    Name and subject are required; all other fields fall back to defaults
    (for example, ``list_ids`` defaults to the single list {1} and ``from_email``
    falls back to the instance settings when omitted).

    Args:
        name: The internal name of the campaign. Required.
        subject: The email subject line. Required.
        list_ids: A set of list IDs to send the campaign to. Defaults to {1}.
        from_email: The 'From' address for campaign emails, either a bare address
            or the ``Name <address>`` form; sent as written apart from surrounding
            whitespace. Defaults to the instance setting when not provided.
        campaign_type: The campaign type, 'regular' or 'optin'.
        content_type: The body format: 'richtext', 'html', 'markdown', or 'plain'.
        body: The campaign body in the configured content type.
        alt_body: The optional plain-text alternative body for multipart HTML emails.
        send_at: Optional time for the campaign to start. Setting it does not schedule the
            campaign: it stays a draft until you move it to
            ``CampaignStatuses.scheduled`` with ``set_campaign_status()``.
        messenger: The delivery channel, usually 'email'.
        template_id: The ID of the template used to render the campaign.
        tags: A list of tags to attach to the campaign.
        headers: A list of custom email headers, each a single-entry dict.
        media_ids: The IDs of uploaded media files (from ``upload_media()``) to
            attach to the campaign.
        timeout_config: Optional per-request timeout; defaults to 10 seconds.

    Returns:
        A Campaign object with the full details of the newly created campaign.

    Raises:
        ValueError: If ``name`` or ``subject`` is empty after stripping.
        OperationNotAllowedError: If the base URL is not set or you have not logged in.
        httpx2.HTTPStatusError: If the server responds with a 4xx or 5xx status.
        ValidationError: If the server returns an empty body or invalid JSON.

    Examples:
        >>> import listmonk
        >>> campaign = listmonk.create_campaign(
        ...     name='June Newsletter',
        ...     subject='Our June Update',
        ...     list_ids={1, 2},
        ...     content_type='html',
        ...     body='<h1>Hello</h1>',
        ... )
        >>> campaign.id
        7
    """
    require_login()
    payload = new_campaign_payload(
        name,
        subject,
        list_ids,
        from_email,
        campaign_type,
        content_type,
        body,
        alt_body,
        send_at,
        messenger,
        template_id,
        tags,
        headers,
        media_ids,
    )
    resp = api_post(urls.campaigns, timeout_config, json=payload)
    return models.Campaign(**parsed_json(resp)['data'])


async def create_campaign_async(
    name: str,
    subject: str,
    list_ids: Optional[set[int]] = None,
    from_email: Optional[str] = None,
    campaign_type: Optional[str] = None,
    content_type: Optional[str] = None,
    body: Optional[str] = None,
    alt_body: Optional[str] = None,
    send_at: Optional[datetime.datetime] = None,
    messenger: Optional[str] = None,
    template_id: Optional[int] = None,
    tags: Optional[list[str]] = None,
    headers: Optional[list[dict[str, Optional[str]]]] = None,
    media_ids: Optional[list[int]] = None,
    timeout_config: Optional[httpx2.Timeout] = None,
) -> models.Campaign:
    """
    Create a new campaign with the given parameters.

    The async twin of create_campaign(): await it. It takes the same arguments, returns the
    same result, and raises the same errors.

    Name and subject are required; all other fields fall back to defaults
    (for example, ``list_ids`` defaults to the single list {1} and ``from_email``
    falls back to the instance settings when omitted).

    Args:
        name: The internal name of the campaign. Required.
        subject: The email subject line. Required.
        list_ids: A set of list IDs to send the campaign to. Defaults to {1}.
        from_email: The 'From' address for campaign emails, either a bare address
            or the ``Name <address>`` form; sent as written apart from surrounding
            whitespace. Defaults to the instance setting when not provided.
        campaign_type: The campaign type, 'regular' or 'optin'.
        content_type: The body format: 'richtext', 'html', 'markdown', or 'plain'.
        body: The campaign body in the configured content type.
        alt_body: The optional plain-text alternative body for multipart HTML emails.
        send_at: Optional time for the campaign to start. Setting it does not schedule the
            campaign: it stays a draft until you move it to
            ``CampaignStatuses.scheduled`` with ``set_campaign_status_async()``.
        messenger: The delivery channel, usually 'email'.
        template_id: The ID of the template used to render the campaign.
        tags: A list of tags to attach to the campaign.
        headers: A list of custom email headers, each a single-entry dict.
        media_ids: The IDs of uploaded media files (from ``upload_media_async()``) to
            attach to the campaign.
        timeout_config: Optional per-request timeout; defaults to 10 seconds.

    Returns:
        A Campaign object with the full details of the newly created campaign.

    Raises:
        ValueError: If ``name`` or ``subject`` is empty after stripping.
        OperationNotAllowedError: If the base URL is not set or you have not logged in.
        httpx2.HTTPStatusError: If the server responds with a 4xx or 5xx status.
        ValidationError: If the server returns an empty body or invalid JSON.

    Examples:
        >>> import listmonk
        >>> campaign = await listmonk.create_campaign_async(
        ...     name='June Newsletter',
        ...     subject='Our June Update',
        ...     list_ids={1, 2},
        ...     content_type='html',
        ...     body='<h1>Hello</h1>',
        ... )
        >>> campaign.id
        7
    """
    require_login()
    payload = new_campaign_payload(
        name,
        subject,
        list_ids,
        from_email,
        campaign_type,
        content_type,
        body,
        alt_body,
        send_at,
        messenger,
        template_id,
        tags,
        headers,
        media_ids,
    )
    resp = await api_post_async(urls.campaigns, timeout_config, json=payload)
    return models.Campaign(**parsed_json(resp)['data'])


def new_campaign_payload(
    name: str,
    subject: str,
    list_ids: Optional[set[int]],
    from_email: Optional[str],
    campaign_type: Optional[str],
    content_type: Optional[str],
    body: Optional[str],
    alt_body: Optional[str],
    send_at: Optional[datetime.datetime],
    messenger: Optional[str],
    template_id: Optional[int],
    tags: Optional[list[str]],
    headers: Optional[list[dict[str, Optional[str]]]],
    media_ids: Optional[list[int]],
) -> dict[str, Any]:
    # Only strip: a display-name form like 'Newsletter <news@example.com>' keeps its case.
    from_email = (from_email or '').strip()
    name = (name or '').strip()
    if not name:
        raise ValueError('Name is required')
    subject = (subject or '').strip()
    if not subject:
        raise ValueError('Subject is required')
    if list_ids is None:
        list_ids = {1}

    model = models.CreateCampaignModel(
        name=name,
        subject=subject,
        lists=list(list_ids),
        from_email=from_email,
        type=campaign_type,
        content_type=content_type,
        body=body,
        altbody=alt_body,
        send_at=send_at,
        messenger=messenger,
        template_id=template_id,
        tags=tags or [],
        headers=headers or [],
        media=media_ids or [],
    )
    return model.model_dump()


# endregion

# region def delete_campaign(campaign_id: int, timeout_config: Optional[httpx2.Timeout] = None) -> bool


def delete_campaign(campaign_id: int, timeout_config: Optional[httpx2.Timeout] = None) -> bool:
    """
    Completely delete a campaign from your system.

    The campaign is first looked up by ID; if no such campaign exists the
    function returns False without issuing a delete request.

    Args:
        campaign_id: The numeric ID of the campaign to delete.
        timeout_config: Optional per-request timeout; defaults to 10 seconds.

    Returns:
        True if the campaign was successfully deleted; False if no campaign with
        the given ID was found or the server reported it was not deleted.

    Raises:
        ValueError: If ``campaign_id`` is falsy (e.g. 0).
        OperationNotAllowedError: If the base URL is not set or you have not logged in.
        httpx2.HTTPStatusError: If the server responds with a 4xx or 5xx status.
        ValidationError: If the server returns an empty body or invalid JSON.

    Examples:
        >>> import listmonk
        >>> listmonk.delete_campaign(7)
        True
    """
    require_login()

    if not campaign_id:
        raise ValueError('Campaign ID is required')

    campaign = campaign_by_id(campaign_id, timeout_config)
    if not campaign:
        return False

    resp = api_delete(urls.campaign_id.format(campaign_id=campaign_id), timeout_config)
    return bool(parsed_json(resp).get('data'))


async def delete_campaign_async(campaign_id: int, timeout_config: Optional[httpx2.Timeout] = None) -> bool:
    """
    Completely delete a campaign from your system.

    The async twin of delete_campaign(): await it. It takes the same arguments, returns the
    same result, and raises the same errors.

    The campaign is first looked up by ID; if no such campaign exists the
    function returns False without issuing a delete request.

    Args:
        campaign_id: The numeric ID of the campaign to delete.
        timeout_config: Optional per-request timeout; defaults to 10 seconds.

    Returns:
        True if the campaign was successfully deleted; False if no campaign with
        the given ID was found or the server reported it was not deleted.

    Raises:
        ValueError: If ``campaign_id`` is falsy (e.g. 0).
        OperationNotAllowedError: If the base URL is not set or you have not logged in.
        httpx2.HTTPStatusError: If the server responds with a 4xx or 5xx status.
        ValidationError: If the server returns an empty body or invalid JSON.

    Examples:
        >>> import listmonk
        >>> await listmonk.delete_campaign_async(7)
        True
    """
    require_login()

    if not campaign_id:
        raise ValueError('Campaign ID is required')

    campaign = await campaign_by_id_async(campaign_id, timeout_config)
    if not campaign:
        return False

    resp = await api_delete_async(urls.campaign_id.format(campaign_id=campaign_id), timeout_config)
    return bool(parsed_json(resp).get('data'))


# endregion

# region def update_campaign(campaign: models.Campaign, media_ids: Optional[list[int]] = None, timeout_config: Optional[httpx2.Timeout] = None) -> Optional[models.Campaign]  # noqa: E501


def update_campaign(
    campaign: models.Campaign,
    media_ids: Optional[list[int]] = None,
    timeout_config: Optional[httpx2.Timeout] = None,
) -> Optional[models.Campaign]:
    """
    Update an existing campaign with the provided campaign information.

    The campaign's target lists are normalized to their IDs before sending, and
    a ``send_at`` value already in the past is dropped so the update does not
    fail on a stale scheduled time (Listmonk then moves a ``scheduled`` campaign
    back to ``draft``). This call cannot otherwise change the campaign's status;
    use set_campaign_status() for that. After the update succeeds, the campaign
    is re-fetched from the server and returned.

    Args:
        campaign: The Campaign object containing the updated information. Must
            have a valid ``id``.
        media_ids: The IDs of uploaded media files (from ``upload_media()``) to
            attach to the campaign. When omitted (None), the campaign's existing
            attachments are kept; pass an empty list to remove all attachments.
        timeout_config: Optional per-request timeout; defaults to 10 seconds.

    Returns:
        The updated Campaign object as freshly fetched from the server, or None
        if the campaign can no longer be found after the update.

    Raises:
        ValueError: If ``campaign`` is None or has no ``id``.
        OperationNotAllowedError: If the base URL is not set or you have not logged in.
        httpx2.HTTPStatusError: If the server responds with a 4xx or 5xx status.
        ValidationError: If the follow-up fetch returns an empty or invalid JSON response.

    Examples:
        >>> import listmonk
        >>> campaign = listmonk.campaign_by_id(7)
        >>> campaign.subject = 'An even better subject'
        >>> listmonk.update_campaign(campaign).subject
        'An even better subject'
    """
    require_login()
    if campaign is None or not campaign.id:
        raise ValueError('Campaign is required')

    payload = campaign_update_payload(campaign, media_ids)
    resp = api_put(urls.campaign_id.format(campaign_id=campaign.id), timeout_config, json=payload)
    resp.raise_for_status()

    return campaign_by_id(campaign.id, timeout_config)


async def update_campaign_async(
    campaign: models.Campaign,
    media_ids: Optional[list[int]] = None,
    timeout_config: Optional[httpx2.Timeout] = None,
) -> Optional[models.Campaign]:
    """
    Update an existing campaign with the provided campaign information.

    The async twin of update_campaign(): await it. It takes the same arguments, returns the
    same result, and raises the same errors.

    The campaign's target lists are normalized to their IDs before sending, and
    a ``send_at`` value already in the past is dropped so the update does not
    fail on a stale scheduled time (Listmonk then moves a ``scheduled`` campaign
    back to ``draft``). This call cannot otherwise change the campaign's status;
    use set_campaign_status_async() for that. After the update succeeds, the campaign
    is re-fetched from the server and returned.

    Args:
        campaign: The Campaign object containing the updated information. Must
            have a valid ``id``.
        media_ids: The IDs of uploaded media files (from ``upload_media_async()``) to
            attach to the campaign. When omitted (None), the campaign's existing
            attachments are kept; pass an empty list to remove all attachments.
        timeout_config: Optional per-request timeout; defaults to 10 seconds.

    Returns:
        The updated Campaign object as freshly fetched from the server, or None
        if the campaign can no longer be found after the update.

    Raises:
        ValueError: If ``campaign`` is None or has no ``id``.
        OperationNotAllowedError: If the base URL is not set or you have not logged in.
        httpx2.HTTPStatusError: If the server responds with a 4xx or 5xx status.
        ValidationError: If the follow-up fetch returns an empty or invalid JSON response.

    Examples:
        >>> import listmonk
        >>> campaign = await listmonk.campaign_by_id_async(7)
        >>> campaign.subject = 'An even better subject'
        >>> (await listmonk.update_campaign_async(campaign)).subject
        'An even better subject'
    """
    require_login()
    if campaign is None or not campaign.id:
        raise ValueError('Campaign is required')

    payload = campaign_update_payload(campaign, media_ids)
    resp = await api_put_async(urls.campaign_id.format(campaign_id=campaign.id), timeout_config, json=payload)
    resp.raise_for_status()

    return await campaign_by_id_async(campaign.id, timeout_config)


def campaign_update_payload(campaign: models.Campaign, media_ids: Optional[list[int]]) -> dict[str, Any]:
    if media_ids is None:
        # Listmonk replaces the attachment set on every update, so default to the
        # campaign's current attachments rather than silently clearing them.
        media_ids = [item['id'] for item in campaign.media or []]

    update_model = models.UpdateCampaignModel(
        name=campaign.name,
        subject=campaign.subject,
        lists=campaign_list_ids(campaign),
        from_email=campaign.from_email,
        type=campaign.type,
        content_type=campaign.content_type,
        body=campaign.body,
        altbody=campaign.altbody,
        send_at=campaign.send_at,
        messenger=campaign.messenger,
        template_id=campaign.template_id,
        tags=campaign.tags,
        headers=campaign.headers,
        media=media_ids,
    )
    return update_model.model_dump()


# endregion

# region def campaign_list_ids(campaign: models.Campaign) -> list[int]


def campaign_list_ids(campaign: models.Campaign) -> list[int]:
    return [item['id'] if isinstance(item, dict) else item for item in campaign.lists]


# endregion

# region def set_campaign_status(campaign_id: int, status: models.CampaignStatuses, timeout_config: Optional[httpx2.Timeout] = None) -> Optional[models.Campaign]  # noqa: E501


def set_campaign_status(
    campaign_id: int,
    status: models.CampaignStatuses,
    timeout_config: Optional[httpx2.Timeout] = None,
) -> Optional[models.Campaign]:
    """
    Move a campaign to a new lifecycle status.

    This is how a campaign is actually sent: a draft only begins delivering once its
    status becomes ``running``. Setting ``paused`` halts an in-flight send and
    ``cancelled`` stops it for good. Note that ``update_campaign()`` cannot do this;
    the server exposes status changes on a separate endpoint.

    Args:
        campaign_id: The numeric ID of the campaign to transition.
        status: The new status. Use the CampaignStatuses enum.
        timeout_config: Optional per-request timeout; defaults to 10 seconds.

    Returns:
        The updated Campaign as returned by the server, or None if no campaign with
        the given ID exists.

    Raises:
        ValueError: If ``campaign_id`` is falsy (e.g. 0), or ``status`` is a string that is not a
            CampaignStatuses value.
        OperationNotAllowedError: If the base URL is not set or you have not logged in.
        httpx2.HTTPStatusError: If the server rejects the transition (for example
            starting a campaign that has already finished).
        ValidationError: If the server returns an empty body or invalid JSON.

    Examples:
        >>> import listmonk
        >>> from listmonk.models import CampaignStatuses
        >>> listmonk.set_campaign_status(42, CampaignStatuses.running)
    """
    require_login()

    if not campaign_id:
        raise ValueError('Campaign ID is required')

    # Check the status before the campaign lookup, so a bad one fails without a request.
    new_status = models.CampaignStatuses(status)

    campaign = campaign_by_id(campaign_id, timeout_config)
    if not campaign:
        return None

    path = urls.campaign_id_status.format(campaign_id=campaign_id)
    resp = api_put(path, timeout_config, json={'status': str(new_status)})
    raw_data = parsed_json(resp)
    campaign_data = raw_data.get('data', {})
    if not campaign_data:
        return None

    return models.Campaign(**campaign_data)


async def set_campaign_status_async(
    campaign_id: int,
    status: models.CampaignStatuses,
    timeout_config: Optional[httpx2.Timeout] = None,
) -> Optional[models.Campaign]:
    """
    Move a campaign to a new lifecycle status.

    The async twin of set_campaign_status(): await it. It takes the same arguments, returns the
    same result, and raises the same errors.

    This is how a campaign is actually sent: a draft only begins delivering once its
    status becomes ``running``. Setting ``paused`` halts an in-flight send and
    ``cancelled`` stops it for good. Note that ``update_campaign_async()`` cannot do this;
    the server exposes status changes on a separate endpoint.

    Args:
        campaign_id: The numeric ID of the campaign to transition.
        status: The new status. Use the CampaignStatuses enum.
        timeout_config: Optional per-request timeout; defaults to 10 seconds.

    Returns:
        The updated Campaign as returned by the server, or None if no campaign with
        the given ID exists.

    Raises:
        ValueError: If ``campaign_id`` is falsy (e.g. 0), or ``status`` is a string that is not a
            CampaignStatuses value.
        OperationNotAllowedError: If the base URL is not set or you have not logged in.
        httpx2.HTTPStatusError: If the server rejects the transition (for example
            starting a campaign that has already finished).
        ValidationError: If the server returns an empty body or invalid JSON.

    Examples:
        >>> import listmonk
        >>> from listmonk.models import CampaignStatuses
        >>> await listmonk.set_campaign_status_async(42, CampaignStatuses.running)
    """
    require_login()

    if not campaign_id:
        raise ValueError('Campaign ID is required')

    # Check the status before the campaign lookup, so a bad one fails without a request.
    new_status = models.CampaignStatuses(status)

    campaign = await campaign_by_id_async(campaign_id, timeout_config)
    if not campaign:
        return None

    path = urls.campaign_id_status.format(campaign_id=campaign_id)
    resp = await api_put_async(path, timeout_config, json={'status': str(new_status)})
    raw_data = parsed_json(resp)
    campaign_data = raw_data.get('data', {})
    if not campaign_data:
        return None

    return models.Campaign(**campaign_data)


# endregion

# region def start_campaign(campaign_id: int, timeout_config: Optional[httpx2.Timeout] = None) -> Optional[models.Campaign]  # noqa: E501


def start_campaign(campaign_id: int, timeout_config: Optional[httpx2.Timeout] = None) -> Optional[models.Campaign]:
    """
    Start sending a campaign.

    This is a convenience wrapper around set_campaign_status that sets the status to
    CampaignStatuses.running.

    Args:
        campaign_id: The numeric ID of the campaign to start.
        timeout_config: Optional per-request timeout; defaults to 10 seconds.

    Returns:
        The updated Campaign as returned by the server, or None if no campaign with
        the given ID exists.

    Raises:
        ValueError: If ``campaign_id`` is falsy (e.g. 0).
        OperationNotAllowedError: If the base URL is not set or you have not logged in.
        httpx2.HTTPStatusError: If the server rejects the transition (for example
            starting a campaign that has already finished).
        ValidationError: If the server returns an empty body or invalid JSON.

    Examples:
        >>> import listmonk
        >>> listmonk.start_campaign(42)
    """
    return set_campaign_status(campaign_id, models.CampaignStatuses.running, timeout_config=timeout_config)


async def start_campaign_async(
    campaign_id: int, timeout_config: Optional[httpx2.Timeout] = None
) -> Optional[models.Campaign]:
    """
    Start sending a campaign.

    The async twin of start_campaign(): await it. It takes the same arguments, returns the
    same result, and raises the same errors.

    This is a convenience wrapper around set_campaign_status_async that sets the status to
    CampaignStatuses.running.

    Args:
        campaign_id: The numeric ID of the campaign to start.
        timeout_config: Optional per-request timeout; defaults to 10 seconds.

    Returns:
        The updated Campaign as returned by the server, or None if no campaign with
        the given ID exists.

    Raises:
        ValueError: If ``campaign_id`` is falsy (e.g. 0).
        OperationNotAllowedError: If the base URL is not set or you have not logged in.
        httpx2.HTTPStatusError: If the server rejects the transition (for example
            starting a campaign that has already finished).
        ValidationError: If the server returns an empty body or invalid JSON.

    Examples:
        >>> import listmonk
        >>> await listmonk.start_campaign_async(42)
    """
    return await set_campaign_status_async(campaign_id, models.CampaignStatuses.running, timeout_config=timeout_config)


# endregion

# region def pause_campaign(campaign_id: int, timeout_config: Optional[httpx2.Timeout] = None) -> Optional[models.Campaign]  # noqa: E501


def pause_campaign(campaign_id: int, timeout_config: Optional[httpx2.Timeout] = None) -> Optional[models.Campaign]:
    """
    Pause a campaign that is currently sending.

    This is a convenience wrapper around set_campaign_status that sets the status to
    CampaignStatuses.paused. A paused campaign can be resumed with start_campaign().

    Args:
        campaign_id: The numeric ID of the campaign to pause.
        timeout_config: Optional per-request timeout; defaults to 10 seconds.

    Returns:
        The updated Campaign as returned by the server, or None if no campaign with
        the given ID exists.

    Raises:
        ValueError: If ``campaign_id`` is falsy (e.g. 0).
        OperationNotAllowedError: If the base URL is not set or you have not logged in.
        httpx2.HTTPStatusError: If the server rejects the transition (for example
            pausing a campaign that is not running).
        ValidationError: If the server returns an empty body or invalid JSON.

    Examples:
        >>> import listmonk
        >>> listmonk.pause_campaign(42)
    """
    return set_campaign_status(campaign_id, models.CampaignStatuses.paused, timeout_config=timeout_config)


async def pause_campaign_async(
    campaign_id: int, timeout_config: Optional[httpx2.Timeout] = None
) -> Optional[models.Campaign]:
    """
    Pause a campaign that is currently sending.

    The async twin of pause_campaign(): await it. It takes the same arguments, returns the
    same result, and raises the same errors.

    This is a convenience wrapper around set_campaign_status_async that sets the status to
    CampaignStatuses.paused. A paused campaign can be resumed with start_campaign_async().

    Args:
        campaign_id: The numeric ID of the campaign to pause.
        timeout_config: Optional per-request timeout; defaults to 10 seconds.

    Returns:
        The updated Campaign as returned by the server, or None if no campaign with
        the given ID exists.

    Raises:
        ValueError: If ``campaign_id`` is falsy (e.g. 0).
        OperationNotAllowedError: If the base URL is not set or you have not logged in.
        httpx2.HTTPStatusError: If the server rejects the transition (for example
            pausing a campaign that is not running).
        ValidationError: If the server returns an empty body or invalid JSON.

    Examples:
        >>> import listmonk
        >>> await listmonk.pause_campaign_async(42)
    """
    return await set_campaign_status_async(campaign_id, models.CampaignStatuses.paused, timeout_config=timeout_config)


# endregion

# region def cancel_campaign(campaign_id: int, timeout_config: Optional[httpx2.Timeout] = None) -> Optional[models.Campaign]  # noqa: E501


def cancel_campaign(campaign_id: int, timeout_config: Optional[httpx2.Timeout] = None) -> Optional[models.Campaign]:
    """
    Stop a campaign for good.

    This is a convenience wrapper around set_campaign_status that sets the status to
    CampaignStatuses.cancelled. Unlike pause_campaign(), a cancelled campaign cannot
    be resumed.

    Args:
        campaign_id: The numeric ID of the campaign to cancel.
        timeout_config: Optional per-request timeout; defaults to 10 seconds.

    Returns:
        The updated Campaign as returned by the server, or None if no campaign with
        the given ID exists.

    Raises:
        ValueError: If ``campaign_id`` is falsy (e.g. 0).
        OperationNotAllowedError: If the base URL is not set or you have not logged in.
        httpx2.HTTPStatusError: If the server rejects the transition (for example
            cancelling a campaign that has already finished).
        ValidationError: If the server returns an empty body or invalid JSON.

    Examples:
        >>> import listmonk
        >>> listmonk.cancel_campaign(42)
    """
    return set_campaign_status(campaign_id, models.CampaignStatuses.cancelled, timeout_config=timeout_config)


async def cancel_campaign_async(
    campaign_id: int, timeout_config: Optional[httpx2.Timeout] = None
) -> Optional[models.Campaign]:
    """
    Stop a campaign for good.

    The async twin of cancel_campaign(): await it. It takes the same arguments, returns the
    same result, and raises the same errors.

    This is a convenience wrapper around set_campaign_status_async that sets the status to
    CampaignStatuses.cancelled. Unlike pause_campaign_async(), a cancelled campaign cannot
    be resumed.

    Args:
        campaign_id: The numeric ID of the campaign to cancel.
        timeout_config: Optional per-request timeout; defaults to 10 seconds.

    Returns:
        The updated Campaign as returned by the server, or None if no campaign with
        the given ID exists.

    Raises:
        ValueError: If ``campaign_id`` is falsy (e.g. 0).
        OperationNotAllowedError: If the base URL is not set or you have not logged in.
        httpx2.HTTPStatusError: If the server rejects the transition (for example
            cancelling a campaign that has already finished).
        ValidationError: If the server returns an empty body or invalid JSON.

    Examples:
        >>> import listmonk
        >>> await listmonk.cancel_campaign_async(42)
    """
    return await set_campaign_status_async(
        campaign_id, models.CampaignStatuses.cancelled, timeout_config=timeout_config
    )


# endregion

# region def test_campaign(campaign_id: int, emails: list[str], timeout_config: Optional[httpx2.Timeout] = None) -> bool  # noqa: E501


def test_campaign(
    campaign_id: int,
    emails: list[str],
    timeout_config: Optional[httpx2.Timeout] = None,
) -> bool:
    """
    Send a one-off test copy of a campaign to specific addresses.

    The campaign is left untouched -- it stays a draft and its stats are unaffected. The
    test copy carries the campaign's subject, body, alternate body, custom headers,
    template, and From address as saved on the server; attachments stay as stored.
    Each address must already exist as a subscriber on the instance. Listmonk does not
    create them: unknown addresses are skipped, and when none of the addresses are known
    the server rejects the request with HTTP 400 ("No known subscribers to test."), which
    surfaces here as httpx2.HTTPStatusError.

    Args:
        campaign_id: The numeric ID of the campaign to test.
        emails: The subscriber email addresses to send the test to. Required.
        timeout_config: Optional per-request timeout; defaults to 10 seconds.

    Returns:
        True if the server accepted the test send; False if no campaign with the
        given ID exists.

    Raises:
        ValueError: If ``campaign_id`` is falsy or ``emails`` is empty.
        OperationNotAllowedError: If the base URL is not set or you have not logged in.
        httpx2.HTTPStatusError: If the server responds with a 4xx or 5xx status, including
            a 400 when none of ``emails`` belong to an existing subscriber.
        ValidationError: If the server returns an empty body or invalid JSON.

    Examples:
        >>> import listmonk
        >>> listmonk.test_campaign(42, ['you@example.com'])
        True
    """
    require_login()

    if not campaign_id:
        raise ValueError('Campaign ID is required')
    if not emails:
        raise ValueError('At least one email address is required')

    campaign = campaign_by_id(campaign_id, timeout_config)
    if not campaign:
        return False

    path = urls.campaign_id_test.format(campaign_id=campaign_id)
    resp = api_post(path, timeout_config, json=campaign_test_payload(campaign, emails))
    return bool(parsed_json(resp).get('data'))


async def test_campaign_async(
    campaign_id: int,
    emails: list[str],
    timeout_config: Optional[httpx2.Timeout] = None,
) -> bool:
    """
    Send a one-off test copy of a campaign to specific addresses.

    The async twin of test_campaign(): await it. It takes the same arguments, returns the
    same result, and raises the same errors.

    The campaign is left untouched -- it stays a draft and its stats are unaffected. The
    test copy carries the campaign's subject, body, alternate body, custom headers,
    template, and From address as saved on the server; attachments stay as stored.
    Each address must already exist as a subscriber on the instance. Listmonk does not
    create them: unknown addresses are skipped, and when none of the addresses are known
    the server rejects the request with HTTP 400 ("No known subscribers to test."), which
    surfaces here as httpx2.HTTPStatusError.

    Args:
        campaign_id: The numeric ID of the campaign to test.
        emails: The subscriber email addresses to send the test to. Required.
        timeout_config: Optional per-request timeout; defaults to 10 seconds.

    Returns:
        True if the server accepted the test send; False if no campaign with the
        given ID exists.

    Raises:
        ValueError: If ``campaign_id`` is falsy or ``emails`` is empty.
        OperationNotAllowedError: If the base URL is not set or you have not logged in.
        httpx2.HTTPStatusError: If the server responds with a 4xx or 5xx status, including
            a 400 when none of ``emails`` belong to an existing subscriber.
        ValidationError: If the server returns an empty body or invalid JSON.

    Examples:
        >>> import listmonk
        >>> await listmonk.test_campaign_async(42, ['you@example.com'])
        True
    """
    require_login()

    if not campaign_id:
        raise ValueError('Campaign ID is required')
    if not emails:
        raise ValueError('At least one email address is required')

    campaign = await campaign_by_id_async(campaign_id, timeout_config)
    if not campaign:
        return False

    path = urls.campaign_id_test.format(campaign_id=campaign_id)
    resp = await api_post_async(path, timeout_config, json=campaign_test_payload(campaign, emails))
    return bool(parsed_json(resp).get('data'))


def campaign_test_payload(campaign: models.Campaign, emails: list[str]) -> dict[str, Any]:
    # The test endpoint re-validates the whole campaign, so it wants the full body
    # back rather than just the recipient list. Listmonk copies subject, body, altbody,
    # headers, from_email, messenger, content_type, and template_id from this request
    # onto the test message; anything omitted would make the test differ from the real
    # send. Media IDs are deliberately not sent: the server appends them to the stored
    # attachments, so re-sending them would attach every file twice.
    return {
        'subscribers': emails,
        'name': campaign.name,
        'subject': campaign.subject,
        'lists': campaign_list_ids(campaign),
        'from_email': campaign.from_email,
        'content_type': campaign.content_type,
        'messenger': campaign.messenger or 'email',
        'type': campaign.type or 'regular',
        'body': campaign.body,
        'altbody': campaign.altbody,
        'headers': campaign.headers,
        'template_id': campaign.template_id,
    }


# endregion


# region def templates(timeout_config: Optional[httpx2.Timeout] = None) -> list[models.Template]


def templates(timeout_config: Optional[httpx2.Timeout] = None) -> list[models.Template]:
    """
    Retrieve all templates defined on the Listmonk instance.

    This fetches both campaign and transactional templates in a single (large)
    paginated request.

    Args:
        timeout_config: Optional per-request timeout; defaults to 10 seconds.

    Returns:
        A list of models.Template objects, one per template on the server.
        Returns an empty list if no templates are defined.

    Raises:
        OperationNotAllowedError: If the base URL has not been set or you have not logged in.
        httpx2.HTTPStatusError: If the server responds with a 4xx or 5xx status.
        ValidationError: If the response is empty or is not valid JSON.

    Examples:
        >>> import listmonk
        >>> [(t.id, t.type) for t in listmonk.templates()]
        [(1, 'campaign'), (3, 'tx')]
    """
    require_login()

    resp = api_get(f'{urls.templates}?page=1&per_page=1000000', timeout_config)
    data = parsed_json(resp)
    return [models.Template(**d) for d in data.get('data', [])]


async def templates_async(timeout_config: Optional[httpx2.Timeout] = None) -> list[models.Template]:
    """
    Retrieve all templates defined on the Listmonk instance.

    The async twin of templates(): await it. It takes the same arguments, returns the
    same result, and raises the same errors.

    This fetches both campaign and transactional templates in a single (large)
    paginated request.

    Args:
        timeout_config: Optional per-request timeout; defaults to 10 seconds.

    Returns:
        A list of models.Template objects, one per template on the server.
        Returns an empty list if no templates are defined.

    Raises:
        OperationNotAllowedError: If the base URL has not been set or you have not logged in.
        httpx2.HTTPStatusError: If the server responds with a 4xx or 5xx status.
        ValidationError: If the response is empty or is not valid JSON.

    Examples:
        >>> import listmonk
        >>> [(t.id, t.type) for t in await listmonk.templates_async()]
        [(1, 'campaign'), (3, 'tx')]
    """
    require_login()

    resp = await api_get_async(f'{urls.templates}?page=1&per_page=1000000', timeout_config)
    data = parsed_json(resp)
    return [models.Template(**d) for d in data.get('data', [])]


# endregion


# region def create_template(...) -> models.Template


# noinspection PyShadowingBuiltins
def create_template(
    name: str,
    body: str,
    type: Optional[str] = None,
    is_default: Optional[bool] = None,
    subject: Optional[str] = None,
    timeout_config: Optional[httpx2.Timeout] = None,
) -> models.Template:
    """
    Create a new template on the Listmonk instance.

    A campaign template's body must contain the placeholder {{ template "content" . }}
    where the rendered campaign content should be injected; one without it is rejected.
    Other template types (such as 'tx' and 'campaign_visual') have no such requirement.

    Args:
        name: The template name. Required; a ValueError is raised if empty.
        body: The template body markup. Required; for campaign templates it must
            contain the {{ template "content" . }} placeholder.
        type: The template type, e.g. 'campaign' or 'tx' (transactional). When omitted,
            the body is checked as a campaign template.
        is_default: Whether the new template should become the default for its type.
        subject: The default subject line for the template, if any.
        timeout_config: Optional per-request timeout; defaults to 10 seconds.

    Returns:
        A models.Template representing the newly created template.

    Raises:
        ValueError: If name is empty, if body is empty, or if a campaign template's
            body does not contain the {{ template "content" . }} placeholder.
        OperationNotAllowedError: If the base URL has not been set or you have not logged in.
        httpx2.HTTPStatusError: If the server responds with a 4xx or 5xx status.
        ValidationError: If the response is empty or is not valid JSON.

    Examples:
        >>> import listmonk
        >>> body = 'Header {{ template "content" . }} Footer'
        >>> tmpl = listmonk.create_template(name='Welcome', body=body, type='tx')
        >>> tmpl.id
        7
    """
    require_login()
    payload = new_template_payload(name, body, type, is_default, subject)

    resp = api_post(urls.templates, timeout_config, json=payload)
    return models.Template(**parsed_json(resp)['data'])


# noinspection PyShadowingBuiltins
async def create_template_async(
    name: str,
    body: str,
    type: Optional[str] = None,
    is_default: Optional[bool] = None,
    subject: Optional[str] = None,
    timeout_config: Optional[httpx2.Timeout] = None,
) -> models.Template:
    """
    Create a new template on the Listmonk instance.

    The async twin of create_template(): await it. It takes the same arguments, returns the
    same result, and raises the same errors.

    A campaign template's body must contain the placeholder {{ template "content" . }}
    where the rendered campaign content should be injected; one without it is rejected.
    Other template types (such as 'tx' and 'campaign_visual') have no such requirement.

    Args:
        name: The template name. Required; a ValueError is raised if empty.
        body: The template body markup. Required; for campaign templates it must
            contain the {{ template "content" . }} placeholder.
        type: The template type, e.g. 'campaign' or 'tx' (transactional). When omitted,
            the body is checked as a campaign template.
        is_default: Whether the new template should become the default for its type.
        subject: The default subject line for the template, if any.
        timeout_config: Optional per-request timeout; defaults to 10 seconds.

    Returns:
        A models.Template representing the newly created template.

    Raises:
        ValueError: If name is empty, if body is empty, or if a campaign template's
            body does not contain the {{ template "content" . }} placeholder.
        OperationNotAllowedError: If the base URL has not been set or you have not logged in.
        httpx2.HTTPStatusError: If the server responds with a 4xx or 5xx status.
        ValidationError: If the response is empty or is not valid JSON.

    Examples:
        >>> import listmonk
        >>> body = 'Header {{ template "content" . }} Footer'
        >>> tmpl = await listmonk.create_template_async(name='Welcome', body=body, type='tx')
        >>> tmpl.id
        7
    """
    require_login()
    payload = new_template_payload(name, body, type, is_default, subject)

    resp = await api_post_async(urls.templates, timeout_config, json=payload)
    return models.Template(**parsed_json(resp)['data'])


# noinspection PyShadowingBuiltins
def new_template_payload(
    name: str, body: str, type: Optional[str], is_default: Optional[bool], subject: Optional[str]
) -> dict[str, Any]:
    name = (name or '').strip()
    if not name:
        raise ValueError('Name is required')
    if not body:
        raise ValueError('Body is required')
    if type in (None, 'campaign') and not content_placeholder.search(body):
        raise ValueError('Campaign templates must contain the placeholder {{ template "content" . }}')

    model = models.CreateTemplateModel(
        name=name,
        subject=subject,
        body=body,
        type=type,
        is_default=is_default,
    )
    return model.model_dump()


# endregion


# region def template_by_id(template_id: int, timeout_config: Optional[httpx2.Timeout] = None) -> Optional[models.Template]  # noqa: E501


def template_by_id(template_id: int, timeout_config: Optional[httpx2.Timeout] = None) -> Optional[models.Template]:
    """
    Retrieve a single template by its numeric ID.

    Args:
        template_id: The numeric ID of the template to retrieve, e.g. 7.
        timeout_config: Optional per-request timeout; defaults to 10 seconds.

    Returns:
        A models.Template built from the server's response for the given ID, or
        None if no template has that ID (Listmonk answers an unknown ID with HTTP 400).

    Raises:
        OperationNotAllowedError: If the base URL has not been set or you have not logged in.
        httpx2.HTTPStatusError: If the server responds with a 4xx or 5xx status other
            than the 400 it uses for an unknown ID.
        ValidationError: If the response is empty or is not valid JSON.

    Examples:
        >>> import listmonk
        >>> tmpl = listmonk.template_by_id(3)
        >>> tmpl.type if tmpl else None
        'tx'
    """
    require_login()

    resp = api_get(urls.template_id.format(template_id=template_id), timeout_config)
    if resp.status_code == 400:
        return None

    data = parsed_json(resp)
    template_data = data.get('data', {})
    if not template_data:
        return None

    return models.Template(**template_data)


async def template_by_id_async(
    template_id: int, timeout_config: Optional[httpx2.Timeout] = None
) -> Optional[models.Template]:
    """
    Retrieve a single template by its numeric ID.

    The async twin of template_by_id(): await it. It takes the same arguments, returns the
    same result, and raises the same errors.

    Args:
        template_id: The numeric ID of the template to retrieve, e.g. 7.
        timeout_config: Optional per-request timeout; defaults to 10 seconds.

    Returns:
        A models.Template built from the server's response for the given ID, or
        None if no template has that ID (Listmonk answers an unknown ID with HTTP 400).

    Raises:
        OperationNotAllowedError: If the base URL has not been set or you have not logged in.
        httpx2.HTTPStatusError: If the server responds with a 4xx or 5xx status other
            than the 400 it uses for an unknown ID.
        ValidationError: If the response is empty or is not valid JSON.

    Examples:
        >>> import listmonk
        >>> tmpl = await listmonk.template_by_id_async(3)
        >>> tmpl.type if tmpl else None
        'tx'
    """
    require_login()

    resp = await api_get_async(urls.template_id.format(template_id=template_id), timeout_config)
    if resp.status_code == 400:
        return None

    data = parsed_json(resp)
    template_data = data.get('data', {})
    if not template_data:
        return None

    return models.Template(**template_data)


# endregion

# region def template_by_name(name: str, timeout_config: Optional[httpx2.Timeout] = None) -> Optional[models.Template]  # noqa: E501


def template_by_name(name: str, timeout_config: Optional[httpx2.Timeout] = None) -> Optional[models.Template]:
    """
    Retrieve a single template by its exact name.

    Listmonk has no server-side filter for templates, so this fetches them all
    with templates() and matches locally. The match is exact and case-sensitive
    against ``Template.name``; surrounding whitespace is stripped from the
    ``name`` argument only. Campaign and transactional (``tx``) templates are
    both searched, so check ``.type`` if you need one kind.

    Listmonk lets two templates share a name. Rather than guess which one you
    meant, this raises ValidationError listing the matching IDs; rename one of
    them, or use template_by_id().

    Args:
        name: The template's name, e.g. ``'Welcome Email'``. Required.
        timeout_config: Optional per-request timeout; defaults to 10 seconds.

    Returns:
        The matching models.Template, or None if no template has that name.

    Raises:
        ValueError: If ``name`` is empty or only whitespace.
        ValidationError: If more than one template has that name, or if the
            server returns an empty body or invalid JSON.
        OperationNotAllowedError: If the base URL has not been set or you have not logged in.
        httpx2.HTTPStatusError: If the server responds with a 4xx or 5xx status.

    Examples:
        >>> import listmonk
        >>> tmpl = listmonk.template_by_name('Welcome Email')
        >>> tmpl.id if tmpl else None
        3
    """
    require_login()
    name = (name or '').strip()
    if not name:
        raise ValueError('Name is required')

    return template_named(templates(timeout_config), name)


async def template_by_name_async(
    name: str, timeout_config: Optional[httpx2.Timeout] = None
) -> Optional[models.Template]:
    """
    Retrieve a single template by its exact name.

    The async twin of template_by_name(): await it. It takes the same arguments, returns the
    same result, and raises the same errors.

    Listmonk has no server-side filter for templates, so this fetches them all
    with templates_async() and matches locally. The match is exact and case-sensitive
    against ``Template.name``; surrounding whitespace is stripped from the
    ``name`` argument only. Campaign and transactional (``tx``) templates are
    both searched, so check ``.type`` if you need one kind.

    Listmonk lets two templates share a name. Rather than guess which one you
    meant, this raises ValidationError listing the matching IDs; rename one of
    them, or use template_by_id_async().

    Args:
        name: The template's name, e.g. ``'Welcome Email'``. Required.
        timeout_config: Optional per-request timeout; defaults to 10 seconds.

    Returns:
        The matching models.Template, or None if no template has that name.

    Raises:
        ValueError: If ``name`` is empty or only whitespace.
        ValidationError: If more than one template has that name, or if the
            server returns an empty body or invalid JSON.
        OperationNotAllowedError: If the base URL has not been set or you have not logged in.
        httpx2.HTTPStatusError: If the server responds with a 4xx or 5xx status.

    Examples:
        >>> import listmonk
        >>> tmpl = await listmonk.template_by_name_async('Welcome Email')
        >>> tmpl.id if tmpl else None
        3
    """
    require_login()
    name = (name or '').strip()
    if not name:
        raise ValueError('Name is required')

    return template_named(await templates_async(timeout_config), name)


def template_named(all_templates: list[models.Template], name: str) -> Optional[models.Template]:
    matches = [t for t in all_templates if t.name == name]
    if not matches:
        return None
    if len(matches) > 1:
        ids = ', '.join(str(t.id) for t in matches)
        raise ValidationError(
            f'{len(matches)} templates are named {name!r} (ids: {ids}); use template_by_id() instead.'
        )

    return matches[0]


# endregion

# region def template_preview_by_id(template_id: int, timeout_config: Optional[httpx2.Timeout] = None) -> models.TemplatePreview  # noqa: E501


def template_preview_by_id(template_id: int, timeout_config: Optional[httpx2.Timeout] = None) -> models.TemplatePreview:
    """
    Render and return a preview of a template.

    The preview is rendered by the server using lorem-ipsum sample content, so it
    can be inspected without sending real data through the template.

    Args:
        template_id: The numeric ID of the template to preview, e.g. 7.
        timeout_config: Optional per-request timeout; defaults to 10 seconds.

    Returns:
        A models.TemplatePreview whose 'preview' field holds the rendered HTML.

    Raises:
        OperationNotAllowedError: If the base URL has not been set or you have not logged in.
        httpx2.HTTPStatusError: If the server responds with a 4xx or 5xx status (e.g. an unknown template ID).

    Examples:
        >>> import listmonk
        >>> listmonk.template_preview_by_id(3).preview[:15]
        '<!doctype html>'
    """
    require_login()

    resp = api_get(urls.template_id_preview.format(template_id=template_id), timeout_config)
    resp.raise_for_status()
    return models.TemplatePreview(preview=resp.text)


async def template_preview_by_id_async(
    template_id: int, timeout_config: Optional[httpx2.Timeout] = None
) -> models.TemplatePreview:
    """
    Render and return a preview of a template.

    The async twin of template_preview_by_id(): await it. It takes the same arguments, returns the
    same result, and raises the same errors.

    The preview is rendered by the server using lorem-ipsum sample content, so it
    can be inspected without sending real data through the template.

    Args:
        template_id: The numeric ID of the template to preview, e.g. 7.
        timeout_config: Optional per-request timeout; defaults to 10 seconds.

    Returns:
        A models.TemplatePreview whose 'preview' field holds the rendered HTML.

    Raises:
        OperationNotAllowedError: If the base URL has not been set or you have not logged in.
        httpx2.HTTPStatusError: If the server responds with a 4xx or 5xx status (e.g. an unknown template ID).

    Examples:
        >>> import listmonk
        >>> (await listmonk.template_preview_by_id_async(3)).preview[:15]
        '<!doctype html>'
    """
    require_login()

    resp = await api_get_async(urls.template_id_preview.format(template_id=template_id), timeout_config)
    resp.raise_for_status()
    return models.TemplatePreview(preview=resp.text)


# endregion


# region def delete_template(template_id: int, timeout_config: Optional[httpx2.Timeout] = None) -> bool


def delete_template(template_id: int, timeout_config: Optional[httpx2.Timeout] = None) -> bool:
    """
    Permanently delete a template from the Listmonk instance.

    The template is first looked up by ID; if it does not exist, no delete is
    attempted and False is returned.

    Args:
        template_id: The numeric ID of the template to delete. Required.
        timeout_config: Optional per-request timeout; defaults to 10 seconds.

    Returns:
        True if the template was deleted successfully. False if no template with
        the given ID exists.

    Raises:
        ValueError: If template_id is falsy (e.g. 0).
        OperationNotAllowedError: If the base URL has not been set or you have not logged in.
        httpx2.HTTPStatusError: If the server responds with a 4xx or 5xx status.
        ValidationError: If the response is empty or is not valid JSON.

    Examples:
        >>> import listmonk
        >>> listmonk.delete_template(3)
        True
    """
    require_login()

    if not template_id:
        raise ValueError('Template ID is required')

    template = template_by_id(template_id, timeout_config)
    if not template:
        return False

    resp = api_delete(urls.template_id.format(template_id=template_id), timeout_config)
    return bool(parsed_json(resp).get('data'))


async def delete_template_async(template_id: int, timeout_config: Optional[httpx2.Timeout] = None) -> bool:
    """
    Permanently delete a template from the Listmonk instance.

    The async twin of delete_template(): await it. It takes the same arguments, returns the
    same result, and raises the same errors.

    The template is first looked up by ID; if it does not exist, no delete is
    attempted and False is returned.

    Args:
        template_id: The numeric ID of the template to delete. Required.
        timeout_config: Optional per-request timeout; defaults to 10 seconds.

    Returns:
        True if the template was deleted successfully. False if no template with
        the given ID exists.

    Raises:
        ValueError: If template_id is falsy (e.g. 0).
        OperationNotAllowedError: If the base URL has not been set or you have not logged in.
        httpx2.HTTPStatusError: If the server responds with a 4xx or 5xx status.
        ValidationError: If the response is empty or is not valid JSON.

    Examples:
        >>> import listmonk
        >>> await listmonk.delete_template_async(3)
        True
    """
    require_login()

    if not template_id:
        raise ValueError('Template ID is required')

    template = await template_by_id_async(template_id, timeout_config)
    if not template:
        return False

    resp = await api_delete_async(urls.template_id.format(template_id=template_id), timeout_config)
    return bool(parsed_json(resp).get('data'))


# endregion


# region def update_template(template: models.Template, timeout_config: Optional[httpx2.Timeout] = None) -> Optional[models.Template]  # noqa: E501


def update_template(
    template: models.Template,
    timeout_config: Optional[httpx2.Timeout] = None,
) -> Optional[models.Template]:
    """
    Update an existing template on the Listmonk instance.

    The template's name, subject, body, and type are sent in the update; the
    is_default flag is not changed by this call (use set_default_template for that).
    After the update succeeds, the template is re-fetched and returned.

    Args:
        template: The models.Template to update. Must be non-None and have an id.
        timeout_config: Optional per-request timeout; defaults to 10 seconds.

    Returns:
        A freshly fetched models.Template reflecting the saved changes.

    Raises:
        ValueError: If template is None or has no id.
        OperationNotAllowedError: If the base URL has not been set or you have not logged in.
        httpx2.HTTPStatusError: If the server responds with a 4xx or 5xx status.
        ValidationError: If the re-fetch response is empty or is not valid JSON.

    Examples:
        >>> import listmonk
        >>> tmpl = listmonk.template_by_id(3)
        >>> tmpl.name = 'Welcome v2'
        >>> listmonk.update_template(tmpl).name
        'Welcome v2'
    """
    require_login()
    if template is None or not template.id:
        raise ValueError('Template is required')

    update_model = models.CreateTemplateModel(
        name=template.name,
        subject=template.subject,
        body=template.body,
        type=template.type,
    )

    resp = api_put(urls.template_id.format(template_id=template.id), timeout_config, json=update_model.model_dump())
    resp.raise_for_status()

    return template_by_id(template.id, timeout_config)


async def update_template_async(
    template: models.Template,
    timeout_config: Optional[httpx2.Timeout] = None,
) -> Optional[models.Template]:
    """
    Update an existing template on the Listmonk instance.

    The async twin of update_template(): await it. It takes the same arguments, returns the
    same result, and raises the same errors.

    The template's name, subject, body, and type are sent in the update; the
    is_default flag is not changed by this call (use set_default_template_async for that).
    After the update succeeds, the template is re-fetched and returned.

    Args:
        template: The models.Template to update. Must be non-None and have an id.
        timeout_config: Optional per-request timeout; defaults to 10 seconds.

    Returns:
        A freshly fetched models.Template reflecting the saved changes.

    Raises:
        ValueError: If template is None or has no id.
        OperationNotAllowedError: If the base URL has not been set or you have not logged in.
        httpx2.HTTPStatusError: If the server responds with a 4xx or 5xx status.
        ValidationError: If the re-fetch response is empty or is not valid JSON.

    Examples:
        >>> import listmonk
        >>> tmpl = await listmonk.template_by_id_async(3)
        >>> tmpl.name = 'Welcome v2'
        >>> (await listmonk.update_template_async(tmpl)).name
        'Welcome v2'
    """
    require_login()
    if template is None or not template.id:
        raise ValueError('Template is required')

    update_model = models.CreateTemplateModel(
        name=template.name,
        subject=template.subject,
        body=template.body,
        type=template.type,
    )

    resp = await api_put_async(
        urls.template_id.format(template_id=template.id), timeout_config, json=update_model.model_dump()
    )
    resp.raise_for_status()

    return await template_by_id_async(template.id, timeout_config)


# endregion


# region def set_default_template(template_id: int, timeout_config: Optional[httpx2.Timeout] = None) -> bool


def set_default_template(template_id: int, timeout_config: Optional[httpx2.Timeout] = None) -> bool:
    """
    Mark the given template as the default for its type.

    The template is first looked up by ID; if it does not exist, the default is
    not changed and False is returned.

    Args:
        template_id: The numeric ID of the template to set as default. Required.
        timeout_config: Optional per-request timeout; defaults to 10 seconds.

    Returns:
        True if the default was set successfully. False if no template with the
        given ID exists.

    Raises:
        ValueError: If template_id is falsy (e.g. 0).
        OperationNotAllowedError: If the base URL has not been set or you have not logged in.
        httpx2.HTTPStatusError: If the server responds with a 4xx or 5xx status.
        ValidationError: If the response is empty or is not valid JSON.

    Examples:
        >>> import listmonk
        >>> listmonk.set_default_template(3)
        True
    """
    require_login()

    if not template_id:
        raise ValueError('Template ID is required')

    template = template_by_id(template_id, timeout_config)
    if not template:
        return False

    resp = api_put(urls.template_id_default.format(template_id=template_id), timeout_config)
    return bool(parsed_json(resp).get('data'))


async def set_default_template_async(template_id: int, timeout_config: Optional[httpx2.Timeout] = None) -> bool:
    """
    Mark the given template as the default for its type.

    The async twin of set_default_template(): await it. It takes the same arguments, returns the
    same result, and raises the same errors.

    The template is first looked up by ID; if it does not exist, the default is
    not changed and False is returned.

    Args:
        template_id: The numeric ID of the template to set as default. Required.
        timeout_config: Optional per-request timeout; defaults to 10 seconds.

    Returns:
        True if the default was set successfully. False if no template with the
        given ID exists.

    Raises:
        ValueError: If template_id is falsy (e.g. 0).
        OperationNotAllowedError: If the base URL has not been set or you have not logged in.
        httpx2.HTTPStatusError: If the server responds with a 4xx or 5xx status.
        ValidationError: If the response is empty or is not valid JSON.

    Examples:
        >>> import listmonk
        >>> await listmonk.set_default_template_async(3)
        True
    """
    require_login()

    if not template_id:
        raise ValueError('Template ID is required')

    template = await template_by_id_async(template_id, timeout_config)
    if not template:
        return False

    resp = await api_put_async(urls.template_id_default.format(template_id=template_id), timeout_config)
    return bool(parsed_json(resp).get('data'))


# endregion


# region def create_list(list_name: str, ...) -> models.MailingList


def create_list(
    list_name: str,
    list_type: str = 'public',
    optin: str = 'single',
    tags: Optional[list[str]] = None,
    description: Optional[str] = None,
    timeout_config: Optional[httpx2.Timeout] = None,
) -> models.MailingList:
    """
    Create a new mailing list on the server.

    The list name is stripped of surrounding whitespace before submission.

    Args:
        list_name: Name of the new list. Required and must be non-empty after
            whitespace is stripped.
        list_type: Visibility of the list. One of 'public' or 'private'.
            Defaults to 'public'.
        optin: Opt-in mode. One of 'single' or 'double'. Defaults to 'single'.
        tags: Optional list of tag strings to associate with the list.
        description: Optional free-text description for the new list.
        timeout_config: Optional per-request timeout; defaults to 10 seconds.

    Returns:
        The MailingList object that was created on the server, including its
        assigned id and uuid.

    Raises:
        OperationNotAllowedError: If the base URL is not set or you are not logged in.
        ValueError: If list_name is empty, or if list_type or optin is not one of
            its accepted values.
        ValidationError: If the server returns an empty or invalid JSON response.
        httpx2.HTTPStatusError: If the server responds with a 4xx or 5xx status.

    Examples:
        >>> import listmonk
        >>> new_list = listmonk.create_list('Newsletter', list_type='public', optin='double')
        >>> new_list.id
        7
    """
    require_login()
    payload = new_list_payload(list_name, list_type, optin, tags, description)

    resp = api_post(urls.lists, timeout_config, json=payload)
    return models.MailingList(**parsed_json(resp)['data'])


async def create_list_async(
    list_name: str,
    list_type: str = 'public',
    optin: str = 'single',
    tags: Optional[list[str]] = None,
    description: Optional[str] = None,
    timeout_config: Optional[httpx2.Timeout] = None,
) -> models.MailingList:
    """
    Create a new mailing list on the server.

    The async twin of create_list(): await it. It takes the same arguments, returns the
    same result, and raises the same errors.

    The list name is stripped of surrounding whitespace before submission.

    Args:
        list_name: Name of the new list. Required and must be non-empty after
            whitespace is stripped.
        list_type: Visibility of the list. One of 'public' or 'private'.
            Defaults to 'public'.
        optin: Opt-in mode. One of 'single' or 'double'. Defaults to 'single'.
        tags: Optional list of tag strings to associate with the list.
        description: Optional free-text description for the new list.
        timeout_config: Optional per-request timeout; defaults to 10 seconds.

    Returns:
        The MailingList object that was created on the server, including its
        assigned id and uuid.

    Raises:
        OperationNotAllowedError: If the base URL is not set or you are not logged in.
        ValueError: If list_name is empty, or if list_type or optin is not one of
            its accepted values.
        ValidationError: If the server returns an empty or invalid JSON response.
        httpx2.HTTPStatusError: If the server responds with a 4xx or 5xx status.

    Examples:
        >>> import listmonk
        >>> new_list = await listmonk.create_list_async('Newsletter', list_type='public', optin='double')
        >>> new_list.id
        7
    """
    require_login()
    payload = new_list_payload(list_name, list_type, optin, tags, description)

    resp = await api_post_async(urls.lists, timeout_config, json=payload)
    return models.MailingList(**parsed_json(resp)['data'])


def new_list_payload(
    list_name: str, list_type: str, optin: str, tags: Optional[list[str]], description: Optional[str]
) -> dict[str, Any]:
    list_name = (list_name or '').strip()

    if not list_name:
        raise ValueError('List name is required')

    if list_type not in ['public', 'private']:
        raise ValueError("list_type must be either 'public' or 'private'")

    if optin not in ['single', 'double']:
        raise ValueError("optin must be either 'single' or 'double'")

    payload: dict[str, Any] = {
        'name': list_name,
        'type': list_type,
        'optin': optin,
    }

    if tags is not None:
        payload['tags'] = tags

    if description is not None:
        payload['description'] = description

    return payload


# endregion


# region def delete_list(list_id: int, timeout_config: Optional[httpx2.Timeout] = None) -> bool


def delete_list(list_id: int, timeout_config: Optional[httpx2.Timeout] = None) -> bool:
    """
    Delete a mailing list by its ID.

    The list's existence is checked first via list_by_id, which raises if the
    list does not exist.

    Args:
        list_id: The numeric ID of the list to delete. Must be a truthy value
            (0 or None is rejected).
        timeout_config: Optional per-request timeout; defaults to 10 seconds.

    Returns:
        True if the server reports the list was deleted, False if the server
        response does not confirm deletion.

    Raises:
        OperationNotAllowedError: If the base URL is not set or you are not logged in.
        ValueError: If list_id is missing or falsy.
        ValidationError: If the server returns an empty or invalid JSON response, or the
            existence check finds no list with the given ID.
        httpx2.HTTPStatusError: If the server responds with a 4xx or 5xx status, which is
            how some Listmonk versions answer the existence check for a missing list.

    Examples:
        >>> import listmonk
        >>> listmonk.delete_list(7)
        True
    """

    require_login()

    if not list_id:
        raise ValueError('List ID is required to delete a list.')

    list_by_id(list_id, timeout_config)  # Raises if there is no such list.

    resp = api_delete(urls.lst.format(list_id=list_id), timeout_config)
    return bool(parsed_json(resp).get('data', False))


async def delete_list_async(list_id: int, timeout_config: Optional[httpx2.Timeout] = None) -> bool:
    """
    Delete a mailing list by its ID.

    The async twin of delete_list(): await it. It takes the same arguments, returns the
    same result, and raises the same errors.

    The list's existence is checked first via list_by_id_async, which raises if the
    list does not exist.

    Args:
        list_id: The numeric ID of the list to delete. Must be a truthy value
            (0 or None is rejected).
        timeout_config: Optional per-request timeout; defaults to 10 seconds.

    Returns:
        True if the server reports the list was deleted, False if the server
        response does not confirm deletion.

    Raises:
        OperationNotAllowedError: If the base URL is not set or you are not logged in.
        ValueError: If list_id is missing or falsy.
        ValidationError: If the server returns an empty or invalid JSON response, or the
            existence check finds no list with the given ID.
        httpx2.HTTPStatusError: If the server responds with a 4xx or 5xx status, which is
            how some Listmonk versions answer the existence check for a missing list.

    Examples:
        >>> import listmonk
        >>> await listmonk.delete_list_async(7)
        True
    """

    require_login()

    if not list_id:
        raise ValueError('List ID is required to delete a list.')

    await list_by_id_async(list_id, timeout_config)  # Raises if there is no such list.

    resp = await api_delete_async(urls.lst.format(list_id=list_id), timeout_config)
    return bool(parsed_json(resp).get('data', False))


# endregion


# region def update_list(list_id: int, ...) -> models.MailingList


def update_list(
    list_id: int,
    list_name: Optional[str] = None,
    list_type: Optional[str] = None,
    status: Optional[str] = None,
    optin: Optional[str] = None,
    tags: Optional[list[str]] = None,
    description: Optional[str] = None,
    timeout_config: Optional[httpx2.Timeout] = None,
) -> models.MailingList:
    """
    Update an existing mailing list on the server.

    Only the parameters you pass (that are not None) are included in the update
    payload, so omitted fields are left unchanged. Listmonk overwrites a list's tags on
    every update, so when ``tags`` is omitted the list's current tags are fetched and
    sent back, which costs one extra request.

    Args:
        list_id: The numeric ID of the list to update. Required.
        list_name: Optional new name for the list (stripped of surrounding whitespace).
        list_type: Optional new visibility. One of 'public' or 'private'.
        status: Optional new status. One of 'active' or 'archived'.
        optin: Optional new opt-in mode. One of 'single' or 'double'.
        tags: Optional new list of tag strings for the list.
        description: Optional new description for the list.
        timeout_config: Optional per-request timeout; defaults to 10 seconds.

    Returns:
        The updated MailingList object as returned by the server.

    Raises:
        OperationNotAllowedError: If the base URL is not set or you are not logged in.
        ValueError: If list_id is missing, or if list_type, status, or optin is not
            one of its accepted values.
        ValidationError: If the server returns an empty or invalid JSON response.
        httpx2.HTTPStatusError: If the server responds with a 4xx or 5xx status.

    Examples:
        >>> import listmonk
        >>> lst = listmonk.update_list(7, list_name='Course News', optin='double')
        >>> lst.name, lst.optin
        ('Course News', 'double')
    """
    require_login()

    if not list_id:
        raise ValueError('List ID is required')

    payload = list_update_payload(list_name, list_type, status, optin, description)
    # Listmonk's update-list query always writes tags, so resend the current ones to keep them.
    payload['tags'] = tags if tags is not None else list_by_id(list_id, timeout_config).tags

    resp = api_put(urls.lst.format(list_id=list_id), timeout_config, json=payload)
    return models.MailingList(**parsed_json(resp)['data'])


async def update_list_async(
    list_id: int,
    list_name: Optional[str] = None,
    list_type: Optional[str] = None,
    status: Optional[str] = None,
    optin: Optional[str] = None,
    tags: Optional[list[str]] = None,
    description: Optional[str] = None,
    timeout_config: Optional[httpx2.Timeout] = None,
) -> models.MailingList:
    """
    Update an existing mailing list on the server.

    The async twin of update_list(): await it. It takes the same arguments, returns the
    same result, and raises the same errors.

    Only the parameters you pass (that are not None) are included in the update
    payload, so omitted fields are left unchanged. Listmonk overwrites a list's tags on
    every update, so when ``tags`` is omitted the list's current tags are fetched and
    sent back, which costs one extra request.

    Args:
        list_id: The numeric ID of the list to update. Required.
        list_name: Optional new name for the list (stripped of surrounding whitespace).
        list_type: Optional new visibility. One of 'public' or 'private'.
        status: Optional new status. One of 'active' or 'archived'.
        optin: Optional new opt-in mode. One of 'single' or 'double'.
        tags: Optional new list of tag strings for the list.
        description: Optional new description for the list.
        timeout_config: Optional per-request timeout; defaults to 10 seconds.

    Returns:
        The updated MailingList object as returned by the server.

    Raises:
        OperationNotAllowedError: If the base URL is not set or you are not logged in.
        ValueError: If list_id is missing, or if list_type, status, or optin is not
            one of its accepted values.
        ValidationError: If the server returns an empty or invalid JSON response.
        httpx2.HTTPStatusError: If the server responds with a 4xx or 5xx status.

    Examples:
        >>> import listmonk
        >>> lst = await listmonk.update_list_async(7, list_name='Course News', optin='double')
        >>> lst.name, lst.optin
        ('Course News', 'double')
    """
    require_login()

    if not list_id:
        raise ValueError('List ID is required')

    payload = list_update_payload(list_name, list_type, status, optin, description)
    # Listmonk's update-list query always writes tags, so resend the current ones to keep them.
    payload['tags'] = tags if tags is not None else (await list_by_id_async(list_id, timeout_config)).tags

    resp = await api_put_async(urls.lst.format(list_id=list_id), timeout_config, json=payload)
    return models.MailingList(**parsed_json(resp)['data'])


def list_update_payload(
    list_name: Optional[str],
    list_type: Optional[str],
    status: Optional[str],
    optin: Optional[str],
    description: Optional[str],
) -> dict[str, Any]:
    """Every field to change except tags, which the caller fills in."""
    if list_type not in [None, 'public', 'private']:
        raise ValueError("list_type must be either 'public' or 'private'")

    if status not in [None, 'active', 'archived']:
        raise ValueError("status must be either 'active' or 'archived'")

    if optin not in [None, 'single', 'double']:
        raise ValueError("optin must be either 'single' or 'double'")

    payload: dict[str, Any] = {}

    if list_name is not None:
        payload['name'] = list_name.strip()

    if list_type is not None:
        payload['type'] = list_type

    if optin is not None:
        payload['optin'] = optin

    if status is not None:
        payload['status'] = status

    if description is not None:
        payload['description'] = description

    return payload


# endregion


# region request helpers


def require_login() -> None:
    if not url_base:
        raise OperationNotAllowedError('URL Base must be set to proceed.')

    if not has_logged_in:
        raise OperationNotAllowedError('You must login before proceeding.')


# The verbs are looked up on httpx2 at call time, so a test (ours, or a user's per the
# docs) can patch httpx2.get and friends without needing a client to inject.
def api_get(path: str, timeout_config: Optional[httpx2.Timeout]) -> httpx2.Response:
    return httpx2.get(
        f'{url_base}{path}',
        auth=basic_auth(),
        headers=core_headers,
        follow_redirects=True,
        timeout=timeout_config or default_timeout,
    )


def api_post(
    path: str,
    timeout_config: Optional[httpx2.Timeout],
    *,
    json: Any = None,
    data: Optional[dict[str, Any]] = None,
    files: Optional[list[tuple[str, tuple[str, bytes]]]] = None,
    headers: Optional[dict[str, str]] = None,
) -> httpx2.Response:
    return httpx2.post(
        f'{url_base}{path}',
        auth=basic_auth(),
        json=json,
        data=data,
        files=files,
        headers=core_headers if headers is None else headers,
        follow_redirects=True,
        timeout=timeout_config or default_timeout,
    )


def api_put(path: str, timeout_config: Optional[httpx2.Timeout], *, json: Any = None) -> httpx2.Response:
    return httpx2.put(
        f'{url_base}{path}',
        auth=basic_auth(),
        json=json,
        headers=core_headers,
        follow_redirects=True,
        timeout=timeout_config or default_timeout,
    )


def api_delete(path: str, timeout_config: Optional[httpx2.Timeout]) -> httpx2.Response:
    return httpx2.delete(
        f'{url_base}{path}',
        auth=basic_auth(),
        headers=core_headers,
        follow_redirects=True,
        timeout=timeout_config or default_timeout,
    )


# The async helpers open a client per call, as httpx2.get does for the sync ones: no pool
# to close, and nothing tied to one event loop. Tests patch httpx2.AsyncClient.get and
# friends, the async counterpart of patching httpx2.get.
async def api_get_async(path: str, timeout_config: Optional[httpx2.Timeout]) -> httpx2.Response:
    async with httpx2.AsyncClient() as client:
        return await client.get(
            f'{url_base}{path}',
            auth=basic_auth(),
            headers=core_headers,
            follow_redirects=True,
            timeout=timeout_config or default_timeout,
        )


async def api_post_async(
    path: str,
    timeout_config: Optional[httpx2.Timeout],
    *,
    json: Any = None,
    data: Optional[dict[str, Any]] = None,
    files: Optional[list[tuple[str, tuple[str, bytes]]]] = None,
    headers: Optional[dict[str, str]] = None,
) -> httpx2.Response:
    async with httpx2.AsyncClient() as client:
        return await client.post(
            f'{url_base}{path}',
            auth=basic_auth(),
            json=json,
            data=data,
            files=files,
            headers=core_headers if headers is None else headers,
            follow_redirects=True,
            timeout=timeout_config or default_timeout,
        )


async def api_put_async(path: str, timeout_config: Optional[httpx2.Timeout], *, json: Any = None) -> httpx2.Response:
    async with httpx2.AsyncClient() as client:
        return await client.put(
            f'{url_base}{path}',
            auth=basic_auth(),
            json=json,
            headers=core_headers,
            follow_redirects=True,
            timeout=timeout_config or default_timeout,
        )


async def api_delete_async(path: str, timeout_config: Optional[httpx2.Timeout]) -> httpx2.Response:
    async with httpx2.AsyncClient() as client:
        return await client.delete(
            f'{url_base}{path}',
            auth=basic_auth(),
            headers=core_headers,
            follow_redirects=True,
            timeout=timeout_config or default_timeout,
        )


def basic_auth() -> httpx2.BasicAuth:
    return httpx2.BasicAuth(username or '', password or '')


def multipart_headers() -> dict[str, str]:
    """The core headers minus Content-Type, which httpx2 sets itself with the multipart boundary."""
    return {name: value for name, value in core_headers.items() if name != 'Content-Type'}


def parsed_json(resp: httpx2.Response) -> dict[str, Any]:
    """Raise httpx2.HTTPStatusError for an error status, and ValidationError for an empty or non-JSON body."""
    resp.raise_for_status()

    if not resp.content:
        raise ValidationError('Empty response from server')

    try:
        return resp.json()
    except ValueError as e:
        raise ValidationError(f'Invalid JSON response from server: {e}')


# endregion
