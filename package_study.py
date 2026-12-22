"""Assemble a public-facing ZIP from an explicit allowlist. No email drafts or raw credentials."""

import hashlib
import zipfile
from pathlib import Path

from study import OUT, ROOT


def archive():
    outputs = sorted(OUT.glob("*.csv")) + [ROOT / "explorer.html"]
    outputs += [
        ROOT / "reports" / "wait-rates.svg",
        OUT / "requests.jsonl",
        OUT / "responses.jsonl",
    ]
    (OUT / "outputs.sha256").write_text(
        "".join(
            f"{hashlib.sha256(f.read_bytes()).hexdigest()}  {f.relative_to(ROOT)}\n"
            for f in outputs
        )
    )
    from verify import check

    check()
    paths = set()
    for pattern in (
        "*.py",
        "*.md",
        ".gitattributes",
        ".gitignore",
        "results.txt",
        "explorer.html",
        "research-note.pdf",
        "reports/*.html",
        "reports/*.svg",
        "study/*.csv",
        "study/*.jsonl",
        "study/*.sha256",
        "runs/cache/*.json",
        "runs/llm-17-24-*/*.csv",
    ):
        paths.update(ROOT.glob(pattern))
    paths.discard(ROOT / "CONTACT.md")
    dest = ROOT / "stale-observations.zip"
    with zipfile.ZipFile(dest, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for path in sorted(paths):
            data = path.read_bytes()
            if path.suffix != ".pdf" and any(
                flag in data for flag in [b"sk-" + b"or-v1-", (str(Path.home()) + "/").encode()]
            ):
                raise ValueError("Unexpected private string in " + str(path.name))
            item = zipfile.ZipInfo(
                "stale-observations/" + path.relative_to(ROOT).as_posix(), (2026, 12, 22, 0, 0, 0)
            )
            item.external_attr = 0o100644 << 16
            z.writestr(item, data, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
    print(dest.name, dest.stat().st_size, "bytes")


if __name__ == "__main__":
    archive()
