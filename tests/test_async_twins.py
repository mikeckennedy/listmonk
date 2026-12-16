"""Every network function in the public API has an awaitable _async twin with the same signature."""

import inspect

import pytest

import listmonk

SYNC_ONLY = {'set_url_base', 'get_base_url', 'campaign_admin_url'}

network_functions = [
    name
    for name in listmonk.__all__
    if inspect.isfunction(getattr(listmonk, name)) and not name.endswith('_async') and name not in SYNC_ONLY
]


@pytest.mark.parametrize('name', network_functions)
def test_network_function_has_an_async_twin_with_the_same_signature(name):
    twin = getattr(listmonk, f'{name}_async', None)

    assert twin is not None, f'listmonk.{name} has no {name}_async twin'
    assert f'{name}_async' in listmonk.__all__
    assert inspect.iscoroutinefunction(twin)
    assert inspect.signature(twin) == inspect.signature(getattr(listmonk, name))


@pytest.mark.parametrize('name', sorted(SYNC_ONLY))
def test_pure_helpers_stay_sync_only(name):
    assert not hasattr(listmonk, f'{name}_async')
