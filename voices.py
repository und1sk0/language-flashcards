# voices.py
# Build voice pools from macOS `say -v '?'`, normalize language inputs,
# and expose helpers for language resolution and voice selection.

import re
import subprocess
from collections import defaultdict
from functools import lru_cache
from typing import Dict, List, Tuple


class Voices:
    """Parses `say -v '?'` output and groups voices by language."""

    # Capture: name, then a locale-like token beginning with a 2-letter lang (en, es, fr, etc.)
    # and continuing until whitespace or '#'. Tolerates things like en_GB_U_SD@sd=gbsct.
    _LINE_RE = re.compile(
        r'^(?P<name>.+?)\s+(?P<locale>[a-z]{2}[^\s#]*)',
        re.IGNORECASE,
    )

    # Strip common tags from the tail of the voice name
    _TAG_RE = re.compile(
        r'\s*\((?:Not Installed|Enhanced|Compact|Premium|High Quality)\)\s*$',
        re.IGNORECASE,
    )

    # ---- Canonical language registry (top languages + English) ----
    # Canonical locale -> Canonical Name
    _CANONICAL: Dict[str, str] = {
        "en": "English",
        "es": "Spanish",
        "fr": "French",
        "de": "German",
        "it": "Italian",
        "pt": "Portuguese",
        "ru": "Russian",
        "zh": "Chinese",
        "ja": "Japanese",
        "ko": "Korean",
        "ar": "Arabic",
        "hi": "Hindi",
        "nl": "Dutch",
        "sv": "Swedish",
        "tr": "Turkish",
        "pl": "Polish",
    }

    # Aliases (name/code variants) -> canonical (name, locale)
    _ALIASES: Dict[str, Tuple[str, str]] = {}
    for _loc, _name in _CANONICAL.items():
        _ALIASES[_name.lower()] = (_name, _loc)   # "german" -> ("German","de")
        _ALIASES[_loc.lower()] = (_name, _loc)    # "de" -> ("German","de")

    # Common extras / regional codes / nicknames
    _ALIASES.update({
        "zh-cn": ("Chinese", "zh"),
        "zh-hans": ("Chinese", "zh"),
        "zh-tw": ("Chinese", "zh"),
        "zh-hant": ("Chinese", "zh"),
        "pt-br": ("Portuguese", "pt"),
        "pt-pt": ("Portuguese", "pt"),
        "mandarin": ("Chinese", "zh"),
        "castilian": ("Spanish", "es"),
    })

    @classmethod
    def resolve(cls, lang_input: str) -> Tuple[str, str]:
        """
        Normalize user input to (CanonicalName, locale).
        Accepts names ("German"), lowercase ("german"), 2-letter codes ("de"),
        and a few region variants ("zh-CN", "pt-BR").
        Raises KeyError if unknown.
        """
        key = (lang_input or "").strip().lower()
        if key in cls._ALIASES:
            return cls._ALIASES[key]
        raise KeyError(f"Unknown language: {lang_input}")

    @classmethod
    def voice_pool(cls, locale: str) -> List[dict]:
        """Return the voices for a given 2-letter locale (e.g., 'de'), or [] if none."""
        return cls.list().get(locale, [])

    @classmethod
    @lru_cache(maxsize=1)
    def list(cls, installed_only: bool = True, tiers=("Enhanced", "Premium")) -> Dict[str, List[dict]]:
        """
        Return dict[str, list[dict]] like:
          {
            "en": [{"name": "Ava", "tier": "Premium", "voice": "Ava (Premium)", "say": "Ava"}, ...],
            "es": [{"name": "Marisol", "tier": "Premium", "voice": "Marisol (Premium)", "say": "Marisol"}, ...],
          }
        Only voices whose tier is in `tiers` are included by default (Enhanced + Premium).
        """
        try:
            out = subprocess.check_output(
                ["/usr/bin/say", "-v", "?"],
                text=True,
                stderr=subprocess.STDOUT,
            )
        except (FileNotFoundError, subprocess.CalledProcessError):
            # Not macOS / no `say` binary / command failed: return empty pools.
            return {}

        grouped: Dict[str, List[dict]] = defaultdict(list)

        for raw_line in out.splitlines():
            line = raw_line.strip()
            m = cls._LINE_RE.match(line)
            if not m:
                continue

            raw_name = m.group("name").strip()
            locale = m.group("locale").replace("-", "_")
            lang = locale.split("_", 1)[0].lower()  # "en_GB_U_SD..." -> "en"

            installed = "(Not Installed)" not in raw_name
            premium = "(Premium)" in raw_name
            enhanced = "(Enhanced)" in raw_name

            # Determine tier label
            if premium:
                tier = "Premium"
            elif enhanced:
                tier = "Enhanced"
            else:
                tier = "Standard"

            # Filters
            if installed_only and not installed:
                continue
            if tiers and tier not in tiers:
                continue

            # Clean the display name (remove trailing tags)
            name = cls._TAG_RE.sub("", raw_name).strip()

            grouped[lang].append({
                "name": name,       # cleaned display name (use this in UIs)
                "tier": tier,
                "voice": raw_name,  # original label (with tags) as printed by `say -v ?`
                "say": name,        # pass THIS to `say -v`
                "locale": locale,
            })

        # Sort voices in each language bucket case-insensitively
        for lang_key in grouped:
            grouped[lang_key].sort(key=lambda v: v["name"].lower())

        # Return languages in alpha order
        return dict(sorted(grouped.items()))