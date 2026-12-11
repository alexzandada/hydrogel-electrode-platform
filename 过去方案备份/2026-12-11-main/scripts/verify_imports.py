#!/usr/bin/env python3
"""Read-only provenance checks; default checks Git-synced source files only."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]


def verify(root, manifests, include_local_data=False):
    root = root.resolve()
    checked = skipped = 0
    errors = []
    for manifest in manifests:
        for item in json.loads(manifest.read_text(encoding='utf-8'))['files']:
            name = item['repository_path']
            target = (root / name).resolve()
            try:
                target.relative_to(root)
            except ValueError:
                errors.append('Unsafe path: ' + name)
                continue
            if not item['tracked'] and not include_local_data:
                skipped += 1
                continue
            if not target.is_file():
                errors.append('Missing: ' + name)
                continue
            digest = hashlib.sha256()
            with target.open('rb') as stream:
                for chunk in iter(lambda: stream.read(1024 * 1024), b''):
                    digest.update(chunk)
            if target.stat().st_size != item['bytes'] or digest.hexdigest() != item['sha256']:
                errors.append('Size/SHA256 mismatch: ' + name)
            else:
                checked += 1
    return checked, skipped, errors


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--include-local-data', action='store_true',
                        help='Also require every Windows-only data file (reads about 6.56 GiB).')
    args = parser.parse_args()
    manifests = sorted((ROOT / 'docs/imports').glob('*-manifest.json'))
    if not manifests:
        raise RuntimeError('No import manifests found.')
    checked, skipped, errors = verify(ROOT, manifests, args.include_local_data)
    for error in errors:
        print(error, file=sys.stderr)
    print('{}: {} matched; {} local-data entries excluded by default; {} errors.'.format(
        'FAIL' if errors else 'PASS', checked, skipped, len(errors)))
    return 1 if errors else 0


if __name__ == '__main__':
    try:
        sys.exit(main())
    except (OSError, ValueError, KeyError, RuntimeError) as exc:
        print('ERROR: ' + str(exc), file=sys.stderr)
        sys.exit(1)
