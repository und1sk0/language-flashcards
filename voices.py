import re
import subprocess
from collections import defaultdict

class Voices:
    """Parses `say -v '?'` output and groups voices by locale."""

    _LINE_RE = re.compile(
        r'^(?P<name>.+?)\s+(?P<locale>[a-z]{2}(?:[-_][A-Za-z0-9]{2,4})+)(?=\s|$)'
    )
    _TAG_RE = re.compile(
        r'\s*\((?:Not Installed|Enhanced|Compact|Premium|High Quality)\)\s*$',
        re.IGNORECASE,
    )

    @classmethod
    def list(cls, installed_only: bool = False):
        out = subprocess.check_output(["/usr/bin/say", "-v", "?"], text=True, stderr=subprocess.STDOUT)
        grouped = defaultdict(list)

        for line in out.splitlines():
            m = cls._LINE_RE.match(line.strip())
            if not m:
                continue
            raw_name = m.group("name").strip()
            locale = m.group("locale").replace("-", "_")
            installed = "(Not Installed)" not in raw_name
            if installed_only and not installed:
                continue

            name = cls._TAG_RE.sub("", raw_name).strip()
            grouped[locale].append(name)

        return {loc: sorted(names, key=str.lower) for loc, names in sorted(grouped.items())}

if __name__ == "__main__":
    by_locale = Voices.list(installed_only=True)
    for loc, names in by_locale.items():
        print(f"{loc}: {', '.join(names)}")
