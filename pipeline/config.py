"""Loads the channel configuration and resolves its paths against the repository root."""
import json
from dataclasses import dataclass
from pathlib import Path


from .merge import deep_merge

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_CONFIG = ROOT / "config" / "channel.json"


@dataclass(frozen=True)
class Config:
    data: dict
    root: Path

    def __getitem__(self, key):
        return self.data[key]

    def path(self, name: str) -> Path:
        return self.root / self.data["paths"][name]

    def merged(self, overrides: dict) -> "Config":
        return Config(deep_merge(self.data, overrides), self.root)

    def for_topic(self, topic: dict) -> "Config":
        """This configuration as a topic wants it: its profile's (config profiles, such as "long"
        for a horizontal video), then its own overrides."""
        profile = self.data["profiles"][topic["profile"]] if "profile" in topic else {}
        return self.merged(profile).merged(topic.get("overrides", {}))


def load_config(path: Path = DEFAULT_CONFIG, root: Path = ROOT) -> Config:
    return Config(json.loads(Path(path).read_text()), root)
