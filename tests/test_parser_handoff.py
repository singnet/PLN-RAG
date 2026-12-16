"""Exercise real parser selection and settings without loading a model."""
import os
import sys
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

import pytest

import config
import parsers
from parsers import canonical_pln_parser as canonical
from parsers import canonical_senf_pln_parser as senf

ROOT = Path(__file__).resolve().parents[1]
FLAGS = ("SENF_SOURCE_ADAPTER", "SENF_ANALYSIS_OWNERSHIP",
         "SENF_COUNTERFACTUAL_ENABLED", "SENF_EXPLICIT_VALIDITY_ENABLED")


def test_compose_and_example_keep_experiments_off():
    compose = [line.strip() for line in (ROOT / "docker-compose.yml").read_text().splitlines()]
    with patch.dict(os.environ, clear=True):
        example = config.Settings(_env_file=ROOT / ".env.example")
    assert example.parser == "canonical_pln"
    assert example.query_execution_policy is None
    assert not example.senf_role_registry_path
    assert "- PARSER=${PLNRAG_PARSER:-canonical_pln}" in compose
    for name in FLAGS:
        assert f"- {name}=${{{name}:-false}}" in compose
        assert getattr(example, name.lower()) is False


@pytest.mark.parametrize("name,enabled,stage7", [
    (None, False, False),
    ("canonical_pln", True, False),
    ("canonical_senf_pln", False, False),
    ("canonical_senf_pln", True, False),
    ("canonical_senf_pln", True, True),
])
def test_parser_selection(monkeypatch, name, enabled, stage7):
    for key in ("PARSER", *FLAGS):
        monkeypatch.delenv(key, raising=False)
    if name:
        monkeypatch.setenv("PARSER", name)
    if enabled:
        for key in FLAGS:
            monkeypatch.setenv(key, "true")
        monkeypatch.setenv("SENF_COUNTERFACTUAL_ENABLED", str(stage7))
    settings = config.Settings(_env_file=None, openai_api_key="offline")
    for module in (parsers, canonical, senf):
        monkeypatch.setattr(module, "get_settings", lambda: settings)
    monkeypatch.setitem(sys.modules, "nl2pln", SimpleNamespace(NL2PLNModule=Mock, pln_spec=None))
    monkeypatch.setattr(canonical, "create_lm", lambda: None)
    parser = parsers.get_parser()
    assert settings.senf_analysis_ownership is enabled
    assert parser._source_adapter is enabled
    if name == "canonical_senf_pln":
        assert type(parser) is senf.CanonicalSENFPLNParser
        assert parser._extractor._source_adapter is enabled
        assert parser._explicit_validity is stage7
    else:
        assert type(parser) is canonical.CanonicalPLNParser
