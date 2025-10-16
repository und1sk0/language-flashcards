import re
import subprocess
from collections import defaultdict

class Voices:
    """Parses `say -v '?'` output and groups voices by language, keeping only Enhanced/Premium."""

    # Capture: name, then a locale token that *begins* with a 2-letter lang (en, es, fr, etc.)
    # and continues until whitespace or '#'. This tolerates things like en_GB_U_SD@sd=gbsct.
    _LINE_RE = re.compile(
        r'^(?P<name>.+?)\s+(?P<locale>[a-z]{2}[^\s#]*)',
        re.IGNORECASE,
    )

    # Strip common tags from the tail of the voice name
    _TAG_RE = re.compile(
        r'\s*\((?:Not Installed|Enhanced|Compact|Premium|High Quality)\)\s*$',
        re.IGNORECASE,
    )

    @classmethod
    def list(cls, installed_only: bool = True, tiers=("Enhanced", "Premium")):
        """
        Return dict[str, list[dict]] like:
          {
            "en": [{"name": "Ava", "tier": "Premium"}, {"name": "Karen", "tier": "Enhanced"}, ...],
            "es": [{"name": "Marisol", "tier": "Premium"}, ...],
          }
        Only voices whose tier is in `tiers` are included (default: Enhanced + Premium).
        """
        out = subprocess.check_output(
            ["/usr/bin/say", "-v", "?"],
            text=True,
            stderr=subprocess.STDOUT,
        )

        grouped: dict[str, list[dict]] = defaultdict(list)

        for raw_line in out.splitlines():
            line = raw_line.strip()
            m = cls._LINE_RE.match(line)
            if not m:
                continue

            raw_name = m.group("name").strip()
            locale = m.group("locale").replace("-", "_")
            lang = locale.split("_", 1)[0].lower()  # e.g., "en_GB_U_SD..." -> "en"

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
            if tier not in tiers:
                continue

            # Clean the display name (remove trailing tags)
            name = cls._TAG_RE.sub("", raw_name).strip()

            grouped[lang].append({
                "name": cls._TAG_RE.sub("", raw_name).strip(),  # for display
                "tier": tier,
                "voice": raw_name,  # full name including (Premium) or (Enhanced)
            })

        # Sort voices in each language bucket case-insensitively
        for lang in grouped:
            grouped[lang].sort(key=lambda v: v["name"].lower())

        # Return languages in alpha order
        return dict(sorted(grouped.items()))

if __name__ == "__main__":
    by_lang = Voices.list(installed_only=True, tiers=("Enhanced", "Premium"))
    for lang, items in by_lang.items():
        names = ", ".join(f'{v["name"]} ({v["tier"]})' for v in items)
        print(f"{lang}: {names}")