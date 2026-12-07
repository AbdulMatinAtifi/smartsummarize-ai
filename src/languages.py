"""Planned languages and their reading directions."""

from dataclasses import dataclass
from types import MappingProxyType
from typing import Literal


@dataclass(frozen=True, slots=True)
class Language:
    name: str
    tier: Literal["primary", "additional", "experimental"]
    direction: Literal["ltr", "rtl"] = "ltr"


LANGUAGES = MappingProxyType({
    "en": Language("English", "primary"),
    "fa": Language("Persian", "primary", "rtl"),
    "ps": Language("Pashto", "primary", "rtl"),
    "zh": Language("Chinese", "primary"),
    "ur": Language("Urdu", "primary", "rtl"),
    "ar": Language("Arabic", "primary", "rtl"),
    "tr": Language("Turkish", "additional"),
    "fr": Language("French", "additional"),
    "es": Language("Spanish", "additional"),
    "ru": Language("Russian", "additional"),
    "hi": Language("Hindi", "additional"),
    "ja": Language("Japanese", "additional"),
    "ko": Language("Korean", "additional"),
    "prs": Language("Dari", "experimental", "rtl"),
})
