from pathlib import Path

import yaml


def test_providers_yaml_valid_chain() -> None:
    """config/providers.yaml defines the Gemini -> Groq fallback chain."""
    path = Path("config/providers.yaml")
    assert path.exists(), "config/providers.yaml must exist"

    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    assert isinstance(data, dict)
    chain = data.get("chain")
    assert isinstance(chain, list)
    assert len(chain) == 2

    names = [entry["name"] for entry in chain]
    assert names == ["gemini", "groq"]

    for entry in chain:
        assert isinstance(entry["base_url"], str)
        assert entry["base_url"].startswith("https://")
        assert isinstance(entry["key_env"], str) and entry["key_env"]
        assert isinstance(entry["model"], str) and entry["model"]
