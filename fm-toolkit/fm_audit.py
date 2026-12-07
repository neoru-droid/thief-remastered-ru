"""Audit Thief fan-mission archives or folders for KEX Remaster compatibility."""

from __future__ import annotations

import argparse
from dataclasses import asdict, dataclass
import json
from pathlib import Path
import re
from typing import Iterator, Sequence
import zipfile

ENCODING_HEADER_RE = re.compile(r"(?i)^\s*//\s*encoding\s*:\s*([^\r\n]*)")


@dataclass(frozen=True)
class AuditIssue:
    """Single compatibility finding inside a fan-mission archive or folder."""

    code: str
    path: str
    detail: str


@dataclass(frozen=True)
class AuditReport:
    """Summary of all compatibility checks for one fan mission."""

    target: str
    checked_files: int
    issues: tuple[AuditIssue, ...]

    @property
    def ok(self) -> bool:
        return len(self.issues) == 0


def is_vfont_bytes(data: bytes) -> bool:
    """Return True when a .fon payload uses the text KEX VFONT format."""
    view = data[3:] if data.startswith(b"\xef\xbb\xbf") else data
    return view.lstrip(b" \t\r\n")[:5].upper() == b"VFONT"


def _iter_target_entries(target: Path) -> Iterator[tuple[str, bytes]]:
    if target.is_file() and target.suffix.lower() in (".zip", ".kpf"):
        with zipfile.ZipFile(target, "r") as zf:
            for info in zf.infolist():
                if info.is_dir():
                    continue
                yield info.filename.replace("\\", "/").lstrip("/"), zf.read(info.filename)
        return
    if target.is_dir():
        for path in sorted(target.rglob("*")):
            if path.is_file():
                yield path.relative_to(target).as_posix(), path.read_bytes()
        return
    raise ValueError(f"Unsupported FM audit target: {target}")


def _audit_text_entry(rel: str, data: bytes, *, require_header: bool) -> list[AuditIssue]:
    issues: list[AuditIssue] = []
    if data.startswith((b"\xff\xfe", b"\xfe\xff")):
        return [AuditIssue("NON_UTF8_TEXT", rel, "Файл сохранён в UTF-16 вместо UTF-8.")]
    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError:
        return [AuditIssue("NON_UTF8_TEXT", rel, "Невалидный UTF-8 (вероятно CP1251/CP866).")]
    if not require_header:
        return issues
    match = ENCODING_HEADER_RE.match(text)
    if not match:
        issues.append(AuditIssue("MISSING_ENCODING_HEADER", rel, "Отсутствует заголовок '// encoding: utf-8'."))
    elif match.group(1).strip().lower() not in ("utf-8", "utf8"):
        issues.append(
            AuditIssue(
                "WRONG_ENCODING_HEADER",
                rel,
                f"Неверная кодировка в заголовке: '{match.group(1).strip()}' вместо utf-8.",
            )
        )
    return issues


def audit_fm_target(target: Path) -> AuditReport:
    """Audit a fan-mission .zip archive or folder for KEX Remaster issues."""
    issues: list[AuditIssue] = []
    seen_lower: dict[str, str] = {}
    checked = 0
    for rel, data in _iter_target_entries(target):
        checked += 1
        low = rel.lower()
        if low in seen_lower and seen_lower[low] != rel:
            issues.append(
                AuditIssue(
                    "CASE_COLLISION",
                    rel,
                    f"Конфликт регистра с '{seen_lower[low]}' (ломает Steam Deck / Linux).",
                )
            )
        else:
            seen_lower[low] = rel

        ext = Path(rel).suffix.lower()
        if ext in (".str", ".sub"):
            issues.extend(_audit_text_entry(rel, data, require_header=(ext == ".str")))
        elif ext == ".fon" and not is_vfont_bytes(data):
            issues.append(
                AuditIssue(
                    "BINARY_FON_CONFLICT",
                    rel,
                    "Старый бинарный .fon (CP1251) перекрывает русские VFONT-шрифты ремастера.",
                )
            )
    return AuditReport(target=str(target), checked_files=checked, issues=tuple(issues))


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Audit Thief fan-mission archive/folder for KEX Remaster.")
    parser.add_argument("target", type=Path, help="Path to FM .zip archive or unpacked FM directory")
    parser.add_argument("--json", action="store_true", dest="as_json", help="Print JSON report")
    args = parser.parse_args(argv)

    report = audit_fm_target(args.target)
    if args.as_json:
        payload = {
            "target": report.target,
            "checked_files": report.checked_files,
            "ok": report.ok,
            "issues": [asdict(item) for item in report.issues],
        }
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        status = "OK" if report.ok else f"ISSUES: {len(report.issues)}"
        print(f"[{status}] {report.target} (files: {report.checked_files})")
        for item in report.issues:
            print(f"  - {item.code}: {item.path} ({item.detail})")
    return 0 if report.ok else 1


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
