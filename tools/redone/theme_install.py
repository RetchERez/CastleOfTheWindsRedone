"""Install or restore an optional interface theme using verified game files."""

from hashlib import sha256
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory

CLASSIC_FILE = 'Classic.bak'
LEGACY_CLASSIC_FILE = 'Classic.bin'
THEME_NAMES = {'warm': 'Warm Stone', 'dark': 'Dark Slate', 'classic': 'Classic'}
THEME_INDEX = 'interface.json'
NATIVE_AUDIO_INDEX = 'audio_runtime.json'


def digest(data):
    return sha256(data).hexdigest()


def apply_checked_patch(original, entry, assets, apply_delta):
    patch = (assets / entry['patch']).read_bytes()
    if digest(patch) != entry['patch_sha256']:
        raise ValueError('The interface patch is damaged. Download Setup again')
    result = apply_delta(original, patch)
    if digest(result) != entry['sha256']:
        raise ValueError('The themed game failed its integrity check')
    return result


def resolve_classic(original, index, assets, apply_delta):
    """Follow verified upgrades and identify compatible installed variants."""
    known = set()
    seen = set()
    while True:
        identity = digest(original)
        if identity in seen:
            raise ValueError('The Classic upgrade chain contains a cycle')
        seen.add(identity)
        known.add(identity)
        known.update(variant['sha256'] for variant in index['bases'][identity].values())
        known.update(index.get('compatible_variants', {}).get(identity, ()))
        upgrade = index.get('classic_upgrades', {}).get(identity)
        if upgrade is None:
            return original, known
        original = apply_checked_patch(original, upgrade, assets, apply_delta)


def bundled_audio(assets):
    manifest = assets / NATIVE_AUDIO_INDEX
    return json.loads(manifest.read_bytes()) if manifest.is_file() else None


def audio_files(classic, assets, audio):
    if not audio or not (dll := audio['bases'].get(digest(classic))):
        return {}
    files = {}
    for name, expected in audio['files'].items():
        if name != dll and not name.startswith('AUDIOMOD/'):
            continue
        data = (assets / 'native_audio' / name).read_bytes()
        if digest(data) != expected:
            raise ValueError('Enhanced Audio files failed their integrity check. Download Setup again')
        files[name] = data
    return files


def theme_output(original, theme, assets, apply_delta, index=None):
    """Return the verified theme bytes from an exact, supported Classic image."""
    if theme == 'classic':
        return original
    if index is None:
        index = json.loads((assets / THEME_INDEX).read_bytes())
    identity = digest(original)
    try:
        entry = index['bases'][identity][theme]
    except KeyError as error:
        raise ValueError('The selected game build does not support this interface theme') from error
    return apply_checked_patch(original, entry, assets, apply_delta)


def theme_changes(installation, theme, assets, apply_delta):
    index = json.loads((assets / THEME_INDEX).read_bytes())
    audio = bundled_audio(assets)
    changes = []
    for chapter in (1, 2):
        name = f'CASTLE{chapter}.EXE'
        directory = f'Castle{chapter}'
        repack = installation / 'Castle of the Winds 1+2' / 'Win3.1'
        candidates = [path for path in (installation / name, *installation.glob(f'Part {chapter} - */{name}'),
                      installation / directory / name, installation / 'Win3.1' / directory / name,
                      repack / directory / name) if path.is_file()]
        if len(candidates) != 1:
            raise ValueError('Choose the folder that contains both chapters')
        executable, = candidates
        if executable.is_symlink():
            raise ValueError('Choose an installation with ordinary game files')
        backup = executable.with_name(f'CASTLE{chapter} ' + CLASSIC_FILE)
        legacy = executable.with_name(f'CASTLE{chapter} ' + LEGACY_CLASSIC_FILE)
        if backup.is_symlink() or legacy.is_symlink():
            raise ValueError('Choose an installation with ordinary theme backups')
        backup_data = backup.read_bytes() if backup.is_file() else None
        legacy_data = legacy.read_bytes() if backup_data is None and legacy.is_file() else None
        previous = executable.read_bytes()
        original = next((data for data in (backup_data, legacy_data, previous) if data is not None))
        classic_hash = digest(original)
        if classic_hash not in index['bases']:
            raise ValueError(f'{name} does not match a supported Classic build')
        original, known = resolve_classic(original, index, assets, apply_delta)
        if digest(previous) not in known:
            raise ValueError(f'{name} was changed after installation')
        target = theme_output(original, theme, assets, apply_delta, index)
        if target != previous:
            changes.append((executable, previous, target))
        if (theme != 'classic' or backup_data is not None or legacy_data is not None) and backup_data != original:
            changes.append((backup, backup_data, original))
        if legacy_data is not None:
            changes.append((legacy, legacy_data, None))
        for relative, contents in audio_files(original, assets, audio).items():
            path = executable.parent / relative
            if path.is_symlink() or path.parent.is_symlink():
                raise ValueError('Choose an installation with ordinary Enhanced Audio files')
            previous = path.read_bytes() if path.exists() else None
            if previous is not None and path.name == 'AUDIO.INI':
                continue
            if contents != previous:
                changes.append((path, previous, contents))
    return changes


def set_theme(installation, theme, assets, apply_delta):
    """Switch an existing install's game files, rolling back on a write failure."""
    if theme not in THEME_NAMES:
        raise ValueError('Choose Warm Stone, Dark Slate or Classic')
    lock = installation / '.redone-theme-installing'
    receipt = installation / 'Interface Theme.txt'
    with lock.open('xb'):
        pass
    try:
        changes = theme_changes(installation, theme, assets, apply_delta)
        with TemporaryDirectory(prefix='.redone-theme-', dir=installation) as temp:
            staging = Path(temp)
            changed = []
            created = []
            try:
                for number, (path, previous, target) in enumerate(changes):
                    current = path.read_bytes() if path.exists() else None
                    if current != previous:
                        raise ValueError(f'{path.name} changed during theme setup')
                    pending = staging / str(number)
                    if target is None:
                        os.replace(path, pending)
                    else:
                        pending.write_bytes(target)
                        if not path.parent.exists():
                            path.parent.mkdir()
                            created.append(path.parent)
                        os.replace(pending, path)
                    changed.append((path, previous))
                pending = staging / receipt.name
                pending.write_text(THEME_NAMES[theme] + '\n', encoding='utf-8')
                os.replace(pending, receipt)
            except (ValueError, OSError):
                for path, original in reversed(changed):
                    if original is None:
                        path.unlink()
                    else:
                        rollback = staging / 'rollback'
                        rollback.write_bytes(original)
                        os.replace(rollback, path)
                for directory in reversed(created):
                    directory.rmdir()
                raise
    finally:
        lock.unlink()
