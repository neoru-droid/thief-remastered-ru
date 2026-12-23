"""Adapt legacy Thief fan missions in fms/ for KEX Remaster (UTF-8 + VFONT-safe) with rollback."""

from __future__ import annotations

import argparse
from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import stat
import sys
import time
from typing import Any, Sequence
import zipfile

from fm_audit import is_vfont_bytes

BACKUP_DIR_NAME = "_backup_neoru"
MANIFEST_NAME = "fm_adapter_manifest.json"
ENCODING_HEADER = "// encoding: utf-8"
SKIP_FOLDERS = {"_backup_neoru", "_backup_zips"}
HEADER_RE = re.compile(r"(?i)^\s*//\s*encoding\s*:[^\r\n]*")


@dataclass(frozen=True)
class AdaptSummary:
    scanned: int
    packed_folders: int
    adapted: int
    converted_texts: int
    disabled_fonts: int


@dataclass(frozen=True)
class RestoreSummary:
    restored_zips: int
    restored_folders: int


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _clear_win32_readonly(path: Path) -> None:
    try:
        import ctypes

        attrs = ctypes.windll.kernel32.GetFileAttributesW(str(path))
        if attrs != -1 and (attrs & 0x3):
            ctypes.windll.kernel32.SetFileAttributesW(str(path), attrs & ~0x3)
    except Exception:
        pass


def _clear_readonly_attr(path: Path) -> None:
    if not path.exists():
        return
    if sys.platform == "win32":
        _clear_win32_readonly(path)
    try:
        os.chmod(path, path.stat().st_mode | stat.S_IWRITE)
    except OSError:
        pass


def _atomic_replace(src: Path, dst: Path) -> None:
    _clear_readonly_attr(src)
    _clear_readonly_attr(dst)
    last_err: OSError | None = None
    for attempt in range(1, 6):
        try:
            os.replace(src, dst)
            return
        except OSError as exc:
            last_err = exc
            _clear_readonly_attr(dst)
            time.sleep(0.2 * attempt)
    assert last_err is not None
    raise last_err


def _split_safe_rel_parts(rel: str) -> list[str]:
    norm = rel.replace("\\", "/")
    if not norm or norm.startswith("/") or "\x00" in norm or ":" in norm:
        raise ValueError(f"Unsafe relative path in manifest: {rel}")
    parts = [p for p in norm.split("/") if p and p != "."]
    if not parts or any(p == ".." for p in parts):
        raise ValueError(f"Invalid relative path in manifest: {rel}")
    return parts


def _assert_safe_rel_path(root: Path, rel: str) -> Path:
    parts = _split_safe_rel_parts(rel)
    root_res = root.resolve()
    cur = root_res
    for part in parts:
        cur = cur / part
        if cur.is_symlink():
            raise ValueError(f"Symlink detected at path: {cur}")
    try:
        cur.resolve().relative_to(root_res)
    except ValueError as exc:
        raise ValueError(f"Path escapes {root}: {rel}") from exc
    return cur


def _try_rmdir_safe(path: Path) -> None:
    if path.is_symlink():
        return
    try:
        path.rmdir()
    except OSError:
        pass


def _prune_empty_parents(path: Path, stop_root: Path) -> None:
    stop_res = stop_root.resolve()
    cur = path
    while cur.is_dir() and not cur.is_symlink():
        try:
            cur_res = cur.resolve()
        except OSError:
            break
        if cur_res == stop_res:
            break
        try:
            cur_res.relative_to(stop_res)
        except ValueError:
            break
        try:
            cur.rmdir()
        except OSError:
            break
        cur = cur.parent


def _remove_empty_dirs_bottom_up(root: Path, *, include_root: bool = True) -> None:
    if not root.is_dir() or root.is_symlink():
        return
    for dir_str, dirnames, _filenames in os.walk(root, topdown=False, followlinks=False):
        dir_p = Path(dir_str)
        if dir_p.is_symlink():
            continue
        for sub in dirnames:
            _try_rmdir_safe(dir_p / sub)
    if include_root:
        _try_rmdir_safe(root)


def _preflight_tracked_files(
    root: Path,
    rel_paths: list[str],
    hashes: dict[str, str] | None = None,
) -> list[tuple[str, Path]]:
    hash_map = {str(k).replace("\\", "/").lower(): str(v).lower() for k, v in (hashes or {}).items()}
    verified: list[tuple[str, Path]] = []
    for rel in rel_paths:
        target = _assert_safe_rel_path(root, rel)
        if not target.exists():
            continue
        if not target.is_file():
            raise ValueError(f"Expected regular file, found non-file: {target}")
        expected = hash_map.get(rel.replace("\\", "/").lower(), "")
        if expected and _sha256_file(target) != expected:
            raise ValueError(
                f"Restore aborted: {rel} was modified after backup. Backup and manifest preserved."
            )
        verified.append((rel, target))
    return verified


def _unlink_verified_files(root: Path, verified: list[tuple[str, Path]]) -> int:
    removed = 0
    for _rel, target in verified:
        if target.exists() and not target.is_symlink() and target.is_file():
            _clear_readonly_attr(target)
            target.unlink()
            removed += 1
            _prune_empty_parents(target.parent, root)
    return removed


def _collect_safe_folder_files(folder: Path) -> list[tuple[str, Path]]:
    if not folder.is_dir() or folder.is_symlink():
        raise ValueError(f"Fan mission folder is not a regular directory: {folder}")
    items: list[tuple[str, Path]] = []
    for root_str, dirnames, filenames in os.walk(folder, topdown=True, followlinks=False):
        root_p = Path(root_str)
        for sub in dirnames:
            if (root_p / sub).is_symlink():
                raise ValueError(f"Symlink detected inside fan mission folder: {root_p / sub}")
        for fname in sorted(filenames):
            fp = root_p / fname
            if fp.is_symlink():
                raise ValueError(f"Symlink detected inside fan mission folder: {fp}")
            if fp.is_file():
                items.append((fp.relative_to(folder).as_posix(), fp))
    return sorted(items, key=lambda pair: pair[0].lower())


def decode_fm_text(data: bytes) -> str:
    """Decode legacy Dark Engine .str/.sub bytes into Python str."""
    if data.startswith(b"\xef\xbb\xbf"):
        return data.decode("utf-8-sig")
    if data.startswith((b"\xff\xfe", b"\xfe\xff")):
        return data.decode("utf-16")
    for enc in ("utf-8", "cp1251", "cp866", "latin-1"):
        try:
            return data.decode(enc)
        except UnicodeDecodeError:
            continue
    return data.decode("utf-8", errors="replace")


def convert_fm_text(data: bytes, *, add_header: bool) -> bytes:
    """Convert .str/.sub bytes to UTF-8 without BOM and normalize '// encoding: utf-8'."""
    text = decode_fm_text(data)
    if add_header:
        nl = "\r\n" if "\r\n" in text else "\n"
        if HEADER_RE.match(text):
            text = HEADER_RE.sub(ENCODING_HEADER, text, count=1)
        else:
            text = f"{ENCODING_HEADER}{nl}{text}"
    return text.encode("utf-8")


def _load_manifest(bak_root: Path) -> dict[str, dict[str, Any]]:
    mpath = bak_root / MANIFEST_NAME
    if not mpath.is_file():
        return {}
    return dict(json.loads(mpath.read_text(encoding="utf-8")).get("archives", {}))


def _save_manifest(bak_root: Path, archives: dict[str, dict[str, Any]]) -> None:
    bak_root.mkdir(parents=True, exist_ok=True)
    mpath = bak_root / MANIFEST_NAME
    payload = {"schema": "NEORU_FM_ADAPTER_V1", "archives": archives}
    mpath.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _pack_single_folder(
    item: Path,
    fms_dir: Path,
    bak_root: Path,
    archives: dict[str, dict[str, Any]],
) -> None:
    zip_path = fms_dir / f"{item.name}.zip"
    folder_files = _collect_safe_folder_files(item)
    bak_folder = _assert_safe_rel_path(bak_root, f"folders/{item.name}")
    if not bak_folder.exists():
        shutil.copytree(item, bak_folder, symlinks=False)
    tmp_zip = zip_path.with_suffix(".zip.neoru_tmp")
    try:
        with zipfile.ZipFile(tmp_zip, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            for rel, fp in folder_files:
                zf.write(fp, rel)
        _atomic_replace(tmp_zip, zip_path)
    finally:
        tmp_zip.unlink(missing_ok=True)
    meta_files = [{"rel": rel, "sha256": _sha256_file(fp)} for rel, fp in folder_files]
    verified = _preflight_tracked_files(item, [rel for rel, _fp in folder_files])
    _unlink_verified_files(item, verified)
    _remove_empty_dirs_bottom_up(item, include_root=True)
    archives[zip_path.name] = {
        "packed_from_folder": True,
        "folder_name": item.name,
        "folder_files": meta_files,
        "orig_sha256": "",
        "patched_sha256": _sha256_file(zip_path),
    }


def _pack_unpacked_folders(
    fms_dir: Path,
    bak_root: Path,
    archives: dict[str, dict[str, Any]],
    *,
    dry_run: bool,
) -> int:
    packed = 0
    for item in sorted(fms_dir.iterdir(), key=lambda p: p.name.lower()):
        if not item.is_dir() or item.is_symlink() or item.name.lower() in SKIP_FOLDERS:
            continue
        if (fms_dir / f"{item.name}.zip").exists():
            continue
        packed += 1
        if not dry_run:
            _pack_single_folder(item, fms_dir, bak_root, archives)
    return packed


def _process_zip_entry(
    name: str,
    raw: bytes,
    *,
    keep_binary_fonts: bool,
) -> tuple[bytes | None, int, int]:
    ext = Path(name).suffix.lower()
    if ext == ".fon" and not keep_binary_fonts and not is_vfont_bytes(raw):
        return None, 0, 1
    if ext in (".str", ".sub"):
        new_bytes = convert_fm_text(raw, add_header=(ext == ".str"))
        if new_bytes != raw:
            return new_bytes, 1, 0
    return raw, 0, 0


def _transform_zip_entries(
    zip_path: Path,
    tmp_zip: Path | None,
    *,
    keep_binary_fonts: bool,
) -> tuple[int, int, bool]:
    conv_texts = 0
    dis_fonts = 0
    with zipfile.ZipFile(zip_path, "r") as zin:
        if any(i.filename.replace("\\", "/").lower().endswith("neoru_layers_manifest.json") for i in zin.infolist()):
            return 0, 0, True
        zout = zipfile.ZipFile(tmp_zip, "w", compression=zipfile.ZIP_DEFLATED) if tmp_zip is not None else None
        try:
            for info in zin.infolist():
                if info.is_dir():
                    continue
                name = info.filename.replace("\\", "/").lstrip("/")
                out_bytes, c_inc, f_inc = _process_zip_entry(
                    name, zin.read(info.filename), keep_binary_fonts=keep_binary_fonts
                )
                conv_texts += c_inc
                dis_fonts += f_inc
                if out_bytes is not None and zout is not None:
                    zout.writestr(name, out_bytes)
        finally:
            if zout is not None:
                zout.close()
    return conv_texts, dis_fonts, False


def _adapt_single_zip(
    zip_path: Path,
    bak_root: Path,
    archives: dict[str, dict[str, Any]],
    *,
    keep_binary_fonts: bool,
    dry_run: bool,
) -> tuple[bool, int, int]:
    tmp_zip = None if dry_run else zip_path.with_suffix(".zip.neoru_tmp")
    try:
        conv, dis, skipped = _transform_zip_entries(zip_path, tmp_zip, keep_binary_fonts=keep_binary_fonts)
        if skipped or (conv == 0 and dis == 0):
            return False, 0, 0
        if dry_run:
            return True, conv, dis
        meta = dict(archives.get(zip_path.name, {}))
        if not meta.get("packed_from_folder"):
            bak_zip = bak_root / "zips" / zip_path.name
            bak_zip.parent.mkdir(parents=True, exist_ok=True)
            if not bak_zip.exists():
                shutil.copy2(zip_path, bak_zip)
                _clear_readonly_attr(bak_zip)
            meta.setdefault("orig_sha256", _sha256_file(bak_zip))
        assert tmp_zip is not None
        _atomic_replace(tmp_zip, zip_path)
        meta["patched_sha256"] = _sha256_file(zip_path)
        meta["converted_texts"] = conv
        meta["disabled_fonts"] = dis
        meta.setdefault("packed_from_folder", False)
        meta.setdefault("folder_name", "")
        archives[zip_path.name] = meta
        return True, conv, dis
    finally:
        if tmp_zip is not None:
            tmp_zip.unlink(missing_ok=True)


def adapt_fms_dir(
    fms_dir: Path,
    *,
    keep_binary_fonts: bool = False,
    dry_run: bool = False,
) -> AdaptSummary:
    """Adapt all unpacked folders and .zip fan missions inside fms_dir."""
    if not fms_dir.is_dir():
        raise FileNotFoundError(f"Папка fms не найдена: {fms_dir}")
    bak_root = fms_dir / BACKUP_DIR_NAME
    archives = _load_manifest(bak_root)
    packed = _pack_unpacked_folders(fms_dir, bak_root, archives, dry_run=dry_run)

    scanned = adapted = total_texts = total_fonts = 0
    for zip_path in sorted(fms_dir.glob("*.zip"), key=lambda p: p.name.lower()):
        scanned += 1
        changed, conv, dis = _adapt_single_zip(
            zip_path,
            bak_root,
            archives,
            keep_binary_fonts=keep_binary_fonts,
            dry_run=dry_run,
        )
        if changed:
            adapted += 1
            total_texts += conv
            total_fonts += dis

    if not dry_run and (packed > 0 or adapted > 0):
        _save_manifest(bak_root, archives)
    return AdaptSummary(scanned, packed, adapted, total_texts, total_fonts)


def _extract_folder_restore_spec(meta: dict[str, Any], bak_folder: Path) -> tuple[list[str], dict[str, str]]:
    raw_items = meta.get("folder_files")
    if isinstance(raw_items, list) and raw_items:
        rels = [str(it["rel"]) for it in raw_items if isinstance(it, dict) and it.get("rel")]
        hashes = {
            str(it["rel"]): str(it.get("sha256", "")).lower()
            for it in raw_items
            if isinstance(it, dict) and it.get("rel") and it.get("sha256")
        }
        return rels, hashes
    return [rel for rel, _fp in _collect_safe_folder_files(bak_folder)], {}


def _restore_one_folder(fms_dir: Path, bak_root: Path, live_zip: Path, meta: dict[str, Any]) -> int:
    folder_name = str(meta.get("folder_name", ""))
    bak_folder = _assert_safe_rel_path(bak_root, f"folders/{folder_name}")
    if not bak_folder.is_dir():
        if live_zip.exists():
            _clear_readonly_attr(live_zip)
            live_zip.unlink()
        return 0
    rels, hashes = _extract_folder_restore_spec(meta, bak_folder)
    verified_bak = _preflight_tracked_files(bak_folder, rels, hashes)
    live_folder = _assert_safe_rel_path(fms_dir, folder_name)
    if live_folder.exists():
        verified_live = _preflight_tracked_files(live_folder, rels)
        _unlink_verified_files(live_folder, verified_live)
        _remove_empty_dirs_bottom_up(live_folder, include_root=True)
    shutil.copytree(bak_folder, live_folder, symlinks=False, dirs_exist_ok=True)
    if live_zip.exists():
        _clear_readonly_attr(live_zip)
        live_zip.unlink()
    _unlink_verified_files(bak_folder, verified_bak)
    _remove_empty_dirs_bottom_up(bak_folder, include_root=True)
    return 1


def _restore_one_zip(bak_root: Path, live_zip: Path, zip_name: str, expected_sha: str) -> int:
    bak_zip = _assert_safe_rel_path(bak_root, f"zips/{zip_name}")
    if not bak_zip.is_file():
        return 0
    if expected_sha and _sha256_file(bak_zip) != expected_sha.lower():
        raise ValueError(f"Повреждена резервная копия: {zip_name}")
    _clear_readonly_attr(live_zip)
    shutil.copy2(bak_zip, live_zip)
    _clear_readonly_attr(live_zip)
    _clear_readonly_attr(bak_zip)
    bak_zip.unlink(missing_ok=True)
    return 1


def restore_fms_dir(fms_dir: Path) -> RestoreSummary:
    """Restore all adapted fan missions inside fms_dir byte-for-byte from _backup_neoru."""
    bak_root = fms_dir / BACKUP_DIR_NAME
    if bak_root.is_symlink():
        raise ValueError(f"Backup directory is a symlink: {bak_root}")
    archives = _load_manifest(bak_root)
    if not archives:
        return RestoreSummary(0, 0)
    rest_zips = rest_folders = 0
    for zip_name, meta in archives.items():
        live_zip = _assert_safe_rel_path(fms_dir, zip_name)
        if meta.get("packed_from_folder"):
            rest_folders += _restore_one_folder(fms_dir, bak_root, live_zip, meta)
        else:
            rest_zips += _restore_one_zip(bak_root, live_zip, zip_name, str(meta.get("orig_sha256", "")))
    mpath = bak_root / MANIFEST_NAME
    if mpath.is_file() and not mpath.is_symlink():
        _clear_readonly_attr(mpath)
        mpath.unlink(missing_ok=True)
    _remove_empty_dirs_bottom_up(bak_root, include_root=True)
    return RestoreSummary(rest_zips, rest_folders)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Adapt or restore legacy Thief fan missions in fms/.")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_adapt = sub.add_parser("adapt", help="Convert legacy FM archives/folders to KEX UTF-8")
    p_adapt.add_argument("--fms-dir", type=Path, required=True)
    p_adapt.add_argument("--keep-binary-fonts", action="store_true")
    p_adapt.add_argument("--dry-run", action="store_true")

    p_rest = sub.add_parser("restore", help="Restore original FM archives/folders from backup")
    p_rest.add_argument("--fms-dir", type=Path, required=True)

    args = parser.parse_args(argv)
    if args.cmd == "adapt":
        res = adapt_fms_dir(args.fms_dir, keep_binary_fonts=args.keep_binary_fonts, dry_run=args.dry_run)
        print(
            f"Scanned: {res.scanned}, packed: {res.packed_folders}, adapted: {res.adapted}, "
            f"texts: {res.converted_texts}, disabled_fonts: {res.disabled_fonts}"
        )
    else:
        res_r = restore_fms_dir(args.fms_dir)
        print(f"Restored zips: {res_r.restored_zips}, folders: {res_r.restored_folders}")
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
