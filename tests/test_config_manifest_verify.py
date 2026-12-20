import json

import pytest

from config_patriot_env import atomic_write_json, verify_config_manifest


def test_verify_config_manifest_ok(tmp_path):
    target = tmp_path / "env_config.json"
    atomic_write_json(target, {"framework_standard": "TEST", "encoding": "UTF-8"})
    assert verify_config_manifest(target) is True


def test_verify_config_manifest_missing(tmp_path):
    with pytest.raises(FileNotFoundError):
        verify_config_manifest(tmp_path / "nope.json")


def test_verify_config_manifest_malformed(tmp_path):
    target = tmp_path / "bad.json"
    target.write_text("{not json", encoding="utf-8")
    with pytest.raises(ValueError):
        verify_config_manifest(target)


def test_verify_config_manifest_non_object(tmp_path):
    target = tmp_path / "list.json"
    target.write_text(json.dumps([1, 2]), encoding="utf-8")
    with pytest.raises(ValueError):
        verify_config_manifest(target)


def test_atomic_write_rejects_non_mapping(tmp_path):
    target = tmp_path / "x.json"
    target.write_text('{"keep": true}', encoding="utf-8")
    with pytest.raises(TypeError):
        atomic_write_json(target, [1, 2])  # type: ignore[arg-type]
    assert json.loads(target.read_text(encoding="utf-8")) == {"keep": True}
