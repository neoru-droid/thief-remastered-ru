"""Extract Thief FM voice files (snd/) into subtitle templates and build KEX [subtitles] sections."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any, Mapping, Sequence
import zipfile

AUDIO_EXTS = {".wav", ".ogg", ".mp3"}


def _iter_audio_rel_paths(source: Path) -> list[str]:
    if source.is_file() and source.suffix.lower() in (".zip", ".crf", ".kpf"):
        with zipfile.ZipFile(source, "r") as zf:
            return sorted(
                i.filename.replace("\\", "/").lstrip("/")
                for i in zf.infolist()
                if not i.is_dir() and Path(i.filename).suffix.lower() in AUDIO_EXTS
            )
    if source.is_dir():
        return sorted(
            p.relative_to(source).as_posix()
            for p in source.rglob("*")
            if p.is_file() and p.suffix.lower() in AUDIO_EXTS
        )
    raise ValueError(f"Unsupported audio source: {source}")


def extract_audio_entries(
    source: Path,
    *,
    prefix_filter: str = "",
) -> dict[str, dict[str, str]]:
    """Build an ordered dict keyed by audio stem for every voice clip under source."""
    want = prefix_filter.strip().lower()
    entries: dict[str, dict[str, str]] = {}
    for rel in _iter_audio_rel_paths(source):
        stem = Path(rel).stem
        if want and not stem.lower().startswith(want):
            continue
        entries.setdefault(stem, {"path": rel, "en": "", "ru": ""})
    return entries


def write_template_json(entries: Mapping[str, Mapping[str, str]], out_path: Path) -> None:
    """Save extracted subtitle template JSON in UTF-8."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(entries, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def escape_kex_string(text: str) -> str:
    """Escape a subtitle line for KEX localization/loc_russian.txt or .sub."""
    cleaned = text.replace("\r\n", "\n").replace("\r", "\n").strip()
    return cleaned.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n")


def build_subtitles_section(
    template_path: Path,
    out_path: Path,
    *,
    field: str = "ru",
    fallback_en: bool = False,
) -> int:
    """Render a UTF-8 KEX [subtitles] section ($STEM = "text") from a translated JSON template."""
    doc: dict[str, dict[str, Any]] = json.loads(template_path.read_text(encoding="utf-8"))
    lines = ["// encoding: utf-8", "", "[subtitles]"]
    written = 0
    for stem in sorted(doc.keys(), key=str.lower):
        row = doc[stem]
        raw = str(row.get(field, "") or "").strip()
        if not raw and fallback_en and field != "en":
            raw = str(row.get("en", "") or "").strip()
        if not raw:
            continue
        lines.append(f'${stem} = "{escape_kex_string(raw)}"')
        written += 1
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return written


def _load_whisper_transcriber(model_name: str, language: str):
    try:
        from faster_whisper import WhisperModel  # type: ignore[import-not-found]
    except ImportError as exc:
        raise RuntimeError(
            "Для авторасшифровки установите faster-whisper: pip install faster-whisper"
        ) from exc
    model = WhisperModel(model_name)

    def _run(audio_path: Path) -> str:
        segments, _ = model.transcribe(str(audio_path), language=language)
        return " ".join(seg.text.strip() for seg in segments if seg.text.strip()).strip()

    return _run


def transcribe_template_whisper(
    template_path: Path,
    snd_dir: Path,
    out_path: Path,
    *,
    model_name: str = "small",
    language: str = "en",
    transcribe_fn=None,
) -> int:
    """Optionally transcribe empty entries in template_path using local faster-whisper (or custom callback)."""
    runner = transcribe_fn or _load_whisper_transcriber(model_name, language)
    doc: dict[str, dict[str, Any]] = json.loads(template_path.read_text(encoding="utf-8"))
    updated = 0
    for row in doc.values():
        if str(row.get(language, "") or "").strip():
            continue
        audio_path = snd_dir / str(row.get("path", ""))
        if not audio_path.is_file():
            continue
        text = str(runner(audio_path) or "").strip()
        if text:
            row[language] = text
            updated += 1
    write_template_json(doc, out_path)
    return updated


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build KEX [subtitles] from Thief FM snd/ audio.")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_ext = sub.add_parser("extract", help="Scan snd/ folder or .zip/.crf into a JSON template")
    p_ext.add_argument("--snd-dir", type=Path, required=True)
    p_ext.add_argument("--out", type=Path, required=True)
    p_ext.add_argument("--filter", default="", dest="prefix_filter")

    p_tr = sub.add_parser("transcribe", help="Transcribe empty lines via local faster-whisper")
    p_tr.add_argument("--template", type=Path, required=True)
    p_tr.add_argument("--snd-dir", type=Path, required=True)
    p_tr.add_argument("--out", type=Path, required=True)
    p_tr.add_argument("--model", default="small")
    p_tr.add_argument("--lang", default="en")

    p_bld = sub.add_parser("build", help="Compile translated JSON into KEX [subtitles]")
    p_bld.add_argument("--input", type=Path, required=True)
    p_bld.add_argument("--out", type=Path, required=True)
    p_bld.add_argument("--field", default="ru")
    p_bld.add_argument("--fallback-en", action="store_true")

    args = parser.parse_args(argv)
    if args.cmd == "extract":
        entries = extract_audio_entries(args.snd_dir, prefix_filter=args.prefix_filter)
        write_template_json(entries, args.out)
        print(f"Extracted {len(entries)} audio stems -> {args.out}")
    elif args.cmd == "transcribe":
        n = transcribe_template_whisper(args.template, args.snd_dir, args.out, model_name=args.model, language=args.lang)
        print(f"Transcribed {n} entries -> {args.out}")
    else:
        n = build_subtitles_section(args.input, args.out, field=args.field, fallback_en=args.fallback_en)
        print(f"Built {n} subtitle lines -> {args.out}")
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
