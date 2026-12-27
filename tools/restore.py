"""Restore the White Moth release beside its source tree. Python 3.12+, standard library only."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import sys
import tempfile
import time
import zipfile
from pathlib import Path, PurePosixPath
from urllib.parse import quote
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parent.parent
ORIGIN = 'https://github.com/ToTopAI/totop-white-moth/releases/download/v2.0.0/'
BUF = 2 ** 20


def sha256(path: Path) -> str:
    with path.open('rb') as src:
        return hashlib.file_digest(src, 'sha256').hexdigest()


def target(path: str) -> Path:
    parts = PurePosixPath(path).parts
    if (not parts or path.startswith('/') or '\\' in path or ':' in path
            or any(p in ('', '.', '..') or (p.startswith('.') and p != '.video-workbench-archive') or p.endswith((' ', '.')) for p in parts)):
        raise ValueError(f'Invalid asset path {path!r}')
    cur = ROOT
    for part in parts:
        cur = cur / part
        if cur.is_symlink() or cur.is_junction():
            raise ValueError(f'Linked path in project {cur}')
    if not cur.resolve().is_relative_to(ROOT):
        raise ValueError(f'Out of tree {path}')
    return cur


def read_manifest(recut=False):
    data = json.loads((ROOT / 'assets.json').read_text(encoding='utf8'))
    if data['repository'] != 'ToTopAI/totop-white-moth' or data['version'] != 'v2.0.0':
        raise SystemExit('The attachment index belongs to a different release.')
    if recut:
        supplement = json.loads((ROOT / 'recut-assets.json').read_text(encoding='utf8'))
        if (supplement['repository'] != data['repository'] or supplement['version'] != 'v2.1.0'
                or supplement['base'] != data['version']):
            raise ValueError('Unsupported recut or original version')
        required = {
            'Summer-Snow-1080p.mp4', 'Summer-Snow-Christmas-1080p.mp4',
            'Liftoff-1080p.mp4', 'The-False-Eye-1080p.mp4', 'Sound-Sources.zip',
            'v02-Summer-Snow.blend', 'v02-Liftoff.blend',
        }
        data['assets'] = [a for a in data['assets'] if a['asset'] in required]
        if len(data['assets']) != len(required):
            raise ValueError('Missing originals for the recut')
        for a in supplement['assets']:
            if not a['asset'].startswith(('Recut-', 'Summer-Snow-Flight-')):
                raise ValueError('Unexpected recut attachment name')
            if not all(p.startswith('六月雪_圣诞新剪/') for p in payload(a)):
                raise ValueError('Recut file outside the edition folder')
            data['assets'].append(a)
    seen_names, seen_paths = set(), set()
    for asset in data['assets']:
        name = asset['asset']
        if not re.fullmatch(r'[a-zA-Z0-9-]+\.(?:zip|mp4|blend)', name) or name in seen_names:
            raise ValueError(f'Unexpected attachment {name!r}')
        seen_names.add(name)
        members = payload(asset)
        for h in [asset, *members.values()]:
            if not re.fullmatch(r'[a-f0-9]{64}', h['sha256']) or h['bytes'] < 0:
                raise ValueError('Invalid asset fingerprint')
        for item in members:
            dest = target(item)
            if str(dest).casefold() in seen_paths:
                raise ValueError(f'Duplicate target {dest}')
            seen_paths.add(str(dest).casefold())
    return data['assets']


def payload(asset):
    return asset['members'] if 'members' in asset else {asset['path']: asset}


def already_here(path: Path, meta: dict) -> bool:
    if not path.exists():
        return False
    if not path.is_file() or path.stat().st_size != meta['bytes'] or sha256(path) != meta['sha256']:
        raise FileExistsError(f'File differs. Back it up before restoring\n{path}')
    return True


def receive(src, dest: Path, meta: dict):
    """Write through a temporary file after checking both size and digest."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    temp = None
    try:
        with tempfile.NamedTemporaryFile(dir=dest.parent, delete=False, suffix='.part') as out:
            temp = Path(out.name)
            digest = hashlib.sha256()
            count = 0
            while block := src.read(BUF):
                count += len(block)
                if count > meta['bytes']:
                    raise ValueError(f'Unexpected size for {dest.name}')
                out.write(block)
                digest.update(block)
        if count != meta['bytes'] or digest.hexdigest() != meta['sha256']:
            raise ValueError(f'Invalid SHA-256 or missing bytes for {dest.name}')
        if dest.exists() or dest.is_symlink():
            raise FileExistsError(dest)
        try:
            os.link(temp, dest)
        except (NotImplementedError, OSError):
            # Filesystems without hard links, e.g. removable exFAT volumes.
            with temp.open('rb') as start, dest.open('xb') as out:
                shutil.copyfileobj(start, out, BUF)
    finally:
        if temp is not None:
            temp.unlink(missing_ok=True)


def download(asset: dict, dest: Path):
    origin = ORIGIN
    if asset['asset'].startswith(('Recut-', 'Summer-Snow-Flight-')):
        origin = ORIGIN.replace('/v2.0.0/', '/v2.1.0/')
    req = Request(origin + quote(asset['asset']), headers={'User-Agent': 'White-Moth-Archive/2.1'})
    for trial in range(3):
        try:
            with urlopen(req, timeout=150) as stream:
                receive(stream, dest, asset)
            return
        except (TimeoutError, ConnectionError, OSError) as err:
            if trial == 2 or isinstance(err, (PermissionError, FileExistsError)):
                raise
            time.sleep(2 + trial * 3)


def restore(args):
    assets = read_manifest(args.recut)
    if args.list:
        for row in assets:
            print(f"{row['asset']:<36} {row['bytes']/2**20:>7.1f} MiB   {row.get('path',str(len(payload(row)))+' files')}")
        return
    count, missing = 0, []
    for row in assets:
        absent = [k for k, meta in payload(row).items() if not already_here(target(k), meta)]
        count += len(payload(row))
        if absent:
            missing.append((row, absent))
    print(f'{count} listed files, {sum(len(m) for _,m in missing)} missing.', flush=True)
    if not missing:
        print('All release files match.')
        return
    if args.check:
        for row, absent in missing:
            print(row['asset'], 'missing', len(absent), 'e.g.', absent[0], file=sys.stderr)
        raise SystemExit(1)
    offline = args.from_dir.resolve(strict=True) if args.from_dir else None
    if offline:
        for row, _ in missing:
            if not already_here(offline / row['asset'], row):
                raise FileNotFoundError(offline / row['asset'])
    for row, absent in missing:
        name = row['asset']
        print('Restoring', name, flush=True)
        if 'path' in row:
            dest = target(row['path'])
            if offline:
                with (offline / name).open('rb') as fd:
                    receive(fd, dest, row)
            else:
                download(row, dest)
            continue
        with tempfile.TemporaryDirectory(dir=ROOT) as td:
            filename = (offline or Path(td)) / name
            if not offline:
                download(row, filename)
            with zipfile.ZipFile(filename) as z:
                if len(z.infolist()) != len(row['members']) or set(z.namelist()) != set(row['members']):
                    raise ValueError(f'Unexpected archive layout in {name}')
                for p in absent:
                    with z.open(p) as fd:
                        receive(fd, target(p), row['members'][p])
    if args.recut:
        print('Ready. Open 六月雪_圣诞新剪/项目说明.md for the Christmas edition.')
    else:
        print('Ready. Open 动作_v02/白蛾_新旧对照.html or one of the packed scenes.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--recut', action='store_true', help='restore Christmas edits and the original assets they need')
    group = parser.add_mutually_exclusive_group()
    group.add_argument('--list', action='store_true', help='show available assets')
    group.add_argument('--from-dir', type=Path, help='restore from a local folder of Release files')
    group.add_argument('--check', action='store_true', help='check local files without downloading')
    restore(parser.parse_args())
