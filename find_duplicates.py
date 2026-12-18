#!/usr/bin/env python3
"""Find duplicate files (by name or content) in a folder and its subfolders.

    python find_duplicates.py FOLDER               preview only, nothing changes
    python find_duplicates.py FOLDER --move        move duplicates into FOLDER/duplicates
    python find_duplicates.py FOLDER --move --keep-one   leave the newest copy in place
    python find_duplicates.py FOLDER --undo        put moved files back
    python find_duplicates.py FOLDER --by-content  match identical files, any name
"""
import argparse
import csv
import hashlib
import os
import re
import shutil
import sys
from collections import defaultdict
from pathlib import Path

DEST_NAME = "duplicates"
LOG_NAME = "moves_log.csv"
# Moving files out of these usually breaks projects.
SKIP_DIRS = {".git", "node_modules", "venv", ".venv", "__pycache__"}


def find_duplicates(root):
    """Return {lowercase name: [paths]} for names that appear more than once."""
    groups = defaultdict(list)
    for folder, dirs, files in os.walk(root):
        folder = Path(folder)
        dirs[:] = sorted(
            d for d in dirs
            if d not in SKIP_DIRS and not (folder == root and d == DEST_NAME)
        )
        for name in sorted(files):
            path = folder / name
            if not path.is_symlink():
                groups[name.lower()].append(path)
    return {name: paths for name, paths in groups.items() if len(paths) > 1}


def file_hash(path):
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


# Names like "photo (1).jpg", "photo - Copy.jpg", "Copy of photo.jpg", "photo_copy.jpg".
COPY_NAME = re.compile(r"\(\d+\)$|[ _-]copy( ?\(?\d+\)?)?$|^copy( \(\d+\))? of ",
                       re.IGNORECASE)


def original_first(path):
    """Sort key: the file most likely to be the original comes first."""
    return (
        bool(COPY_NAME.search(path.stem)),  # names that look like copies go last
        len(path.parts),                    # then closest to the top folder
        path.stat().st_mtime,               # then oldest
        len(path.name),
        str(path),
    )


def find_identical(root):
    """Return {group label: [paths]} for files with identical content."""
    by_size = defaultdict(list)
    for folder, dirs, files in os.walk(root):
        folder = Path(folder)
        dirs[:] = sorted(
            d for d in dirs
            if d not in SKIP_DIRS and not (folder == root and d == DEST_NAME)
        )
        for name in sorted(files):
            path = folder / name
            try:
                # Empty files are all "identical", so leave them alone.
                if not path.is_symlink() and path.stat().st_size > 0:
                    by_size[path.stat().st_size].append(path)
            except OSError as error:
                print(f"Skipped {path}: {error}")

    groups = {}
    # Only files of the same size can match, so only those get read.
    for paths in by_size.values():
        if len(paths) < 2:
            continue
        by_hash = defaultdict(list)
        for path in paths:
            try:
                by_hash[file_hash(path)].append(path)
            except OSError as error:
                print(f"Skipped {path}: {error}")
        for digest, matches in by_hash.items():
            if len(matches) > 1:
                # First in the list is the one --keep-one leaves in place.
                matches.sort(key=original_first)
                groups[f"{matches[0].name.lower()}_{digest[:8]}"] = matches
    return groups


def free_path(folder, original):
    """Return a numbered file name in folder that does not exist yet."""
    number = 1
    while True:
        target = folder / f"{original.stem}_{number}{original.suffix}"
        if not target.exists():
            return target
        number += 1


def process(root, move, keep_one, by_content):
    groups = find_identical(root) if by_content else find_duplicates(root)
    if not groups:
        print("No duplicates found.")
        return

    log_path = root / DEST_NAME / LOG_NAME
    count = 0

    for name, paths in sorted(groups.items()):
        if by_content:
            label = "identical content"
        else:
            try:
                same = len({file_hash(p) for p in paths}) == 1
                paths.sort(key=original_first)
            except OSError as error:
                print(f"Skipped '{name}': {error}")
                continue
            label = "identical content" if same else "DIFFERENT content"
        print(f"\n{name}  ({len(paths)} copies, {label})")

        for index, path in enumerate(paths):
            if keep_one and index == 0:
                print(f"  keep  {path.relative_to(root)}")
                continue
            print(f"  {'moved' if move else 'would move'}  {path.relative_to(root)}")
            count += 1
            if not move:
                continue

            folder_name = f"{name}_files" if name == LOG_NAME else name
            group_dir = root / DEST_NAME / folder_name
            group_dir.mkdir(parents=True, exist_ok=True)
            target = free_path(group_dir, path)
            is_new_log = not log_path.exists()
            with log_path.open("a", newline="", encoding="utf-8") as handle:
                writer = csv.writer(handle)
                if is_new_log:
                    writer.writerow(["original", "moved_to"])
                try:
                    shutil.move(str(path), str(target))
                except OSError as error:
                    print(f"    failed: {error}")
                    count -= 1
                    continue
                writer.writerow([path.relative_to(root), target.relative_to(root)])

    if move:
        print(f"\nMoved {count} files. Log: {log_path}")
    else:
        print(f"\nPreview only: {count} files would move. Add --move to do it.")


def undo(root):
    log_path = root / DEST_NAME / LOG_NAME
    if not log_path.exists():
        print("Nothing to undo.")
        return

    with log_path.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))

    remaining = []
    for row in reversed(rows):
        original = root / row["original"]
        moved = root / row["moved_to"]
        if original.exists() or not moved.exists():
            print(f"Skipped: {row['original']}")
            remaining.append(row)
            continue
        original.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(moved), str(original))
        print(f"Restored: {row['original']}")

    if remaining:
        with log_path.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=["original", "moved_to"])
            writer.writeheader()
            writer.writerows(reversed(remaining))
    else:
        log_path.unlink()


def main():
    parser = argparse.ArgumentParser(description="Find duplicate files.")
    parser.add_argument("folder", help="folder to scan")
    parser.add_argument("--move", action="store_true", help="actually move files")
    parser.add_argument("--keep-one", action="store_true",
                        help="leave the original where it is")
    parser.add_argument("--by-content", action="store_true",
                        help="match identical files, whatever their names")
    parser.add_argument("--undo", action="store_true", help="restore moved files")
    args = parser.parse_args()

    root = Path(args.folder).expanduser().resolve()
    if not root.is_dir():
        sys.exit(f"Not a folder: {root}")

    if args.undo:
        undo(root)
    else:
        process(root, args.move, args.keep_one, args.by_content)


if __name__ == "__main__":
    main()