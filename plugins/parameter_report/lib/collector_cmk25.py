"""Checkmk 2.5 adapter of the collector: load the configuration as `cmk -D` does.

Only in the MKP for Checkmk 2.5. Reference: cmk.base.modes.check_mk.mode_dump_hosts.
"""

from __future__ import annotations

import contextlib
from collections.abc import Callable, Mapping, Sequence
from typing import Any

from cmk.base.app import make_app
from cmk.base.modes.check_mk import (
    BundledHostRulesetMatcher,
    config,
    load_checks,
    load_config,
    make_final_service_name_config,
)

from .model import LoadedConfig

# Every Checkmk function this adapter relies on (tests/test_checkmk_imports.py)
INTERNALS: Mapping[str, Callable[..., Any]] = {
    "make_app": make_app,
    "load_checks": load_checks,
    "load_config": load_config,
    "make_final_service_name_config": make_final_service_name_config,
    "BundledHostRulesetMatcher": BundledHostRulesetMatcher,
    "EnforcedServicesTable": config.EnforcedServicesTable,
}


def load(edition: Any) -> LoadedConfig:
    """Check plugins and the configuration."""
    app = make_app(edition)
    plugins = load_checks()
    loaded = load_config(plugins, app.get_builtin_host_labels)
    cache = loaded.config_cache
    return LoadedConfig(
        plugins, cache, loaded.loaded_config, cache.hosts_config, cache.host_tags, cache
    )


def processed_hosts(loaded: LoadedConfig, hosts: set[Any]) -> contextlib.AbstractContextManager:
    """Limit rule matching to these hosts."""
    loaded.cache.ruleset_matcher.ruleset_optimizer.set_all_processed_hosts(hosts)
    return contextlib.nullcontext()


def service_name_config(loaded: LoadedConfig) -> Any:
    cache = loaded.cache
    return cache.make_passive_service_name_config(
        make_final_service_name_config(loaded.loaded_config, cache.ruleset_matcher)
    )


def enforced_services(loaded: LoadedConfig, service_names: Any) -> Any:
    cache = loaded.cache
    return config.EnforcedServicesTable(
        BundledHostRulesetMatcher(
            loaded.loaded_config.static_checks,
            cache.ruleset_matcher,
            cache.label_manager.labels_of_host,
        ),
        service_names,
        loaded.plugins.check_plugins,
        cache.label_manager.labels_of_service,
    )


def host_path(loaded: LoadedConfig, host: Any) -> str:
    """Setup folder file of a host, e.g. "/wato/linux/web/"."""
    return str(loaded.cache.host_path(host))


def nodes(loaded: LoadedConfig, host: Any) -> Sequence[Any]:
    return loaded.cache.nodes(host)


def evaluate(params: Any, is_active: Callable[[str], bool]) -> Mapping[str, object]:
    """Effective parameters for the given time period state."""
    return params.evaluate(is_active)
