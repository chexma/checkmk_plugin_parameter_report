"""Checkmk 3.0 adapter of the collector: load the configuration as `cmk -D` does.

Only in the MKP for Checkmk 3.0. Reference:
cmk.plugins.checkmk.cli.handlers.dump._dump_hosts. Differences to 2.5: the
command line code moved to cmk.plugins.checkmk.cli, config.load() replaces
load_config(), group accessors moved to CoreObjectsConfig, host tags and
paths come with the loading result, processed_hosts is a context manager and
evaluate() wants debug.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from contextlib import AbstractContextManager
from typing import Any

import cmk.utils.paths
from cmk.base import config
from cmk.base.configlib.servicename import make_final_service_name_config
from cmk.plugins.checkmk.cli.handlers.agent_based import load_checks
from cmk.ruleset_matcher.matcher import BundledHostRulesetMatcher

from .model import LoadedConfig

# Every Checkmk function this adapter relies on (tests/test_checkmk_imports.py)
INTERNALS: Mapping[str, Callable[..., Any]] = {
    "load_checks": load_checks,
    "load": config.load,
    "CoreObjectsConfig": config.CoreObjectsConfig,
    "make_final_service_name_config": make_final_service_name_config,
    "BundledHostRulesetMatcher": BundledHostRulesetMatcher,
    "EnforcedServicesTable": config.EnforcedServicesTable,
}


def load(edition: Any) -> LoadedConfig:
    """Check plugins and the configuration (the edition is not needed on 3.0)."""
    plugins = load_checks(debug=False)
    result = config.load(validate_hosts=True, omd_root=cmk.utils.paths.omd_root, debug=False)
    cache = result.config_cache
    groups = config.CoreObjectsConfig(
        result.loaded_config, cache.ruleset_matcher, cache.label_manager
    )
    return LoadedConfig(
        plugins, cache, result.loaded_config, result.hosts_config, result.host_tags, groups
    )


def processed_hosts(loaded: LoadedConfig, hosts: set[Any]) -> AbstractContextManager:
    """Limit rule matching to these hosts while the context is open."""
    return loaded.cache.ruleset_matcher.ruleset_optimizer.processed_hosts(hosts)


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
    return str(loaded.hosts_config.host_paths.get(host, ""))


def nodes(loaded: LoadedConfig, host: Any) -> Sequence[Any]:
    return loaded.hosts_config.clusters.get(host, ())


def evaluate(params: Any, is_active: Callable[[str], bool]) -> Mapping[str, object]:
    """Effective parameters for the given time period state."""
    return params.evaluate(is_active, debug=False)
