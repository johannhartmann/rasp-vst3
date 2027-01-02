"""Exercise the actual NSIS setup in an isolated profile root on Windows."""
import argparse
from hashlib import sha256
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory


def files(root):
    return {p.relative_to(root): sha256(p.read_bytes()).digest()
            for p in root.rglob('*') if p.is_file()}


def check(directory, source):
    setup, = directory.glob('*.exe')
    digest = sha256(setup.read_bytes()).hexdigest()
    if (directory/'SHA256SUMS').read_text().split() != [digest, setup.name]:
        raise ValueError('Incorrect installer checksum')
    expected = files(source)
    if not expected:
        raise ValueError('Empty reference bundle')
    with TemporaryDirectory(prefix='Installer test ', dir=directory.resolve()) as tmp:
        root = Path(tmp)
        vst = root/'Programs/Common/VST3'
        installed = vst/'whisky-and-cigars.vst3'

        def run(success=True):
            # NSIS requires /D to be the last argument, unquoted even with spaces.
            result = subprocess.run(f'"{setup.resolve()}" /S /D={root}', timeout=90)
            if (result.returncode == 0) != success:
                raise RuntimeError(f'Unexpected setup exit code {result.returncode}')
            if success and files(installed) != expected:
                raise ValueError('Installed files differ from the tested bundle')

        run()
        (installed/'old.txt').write_text('previous version')
        previous = files(installed)
        run()
        backup, = (root/'whisky-and-cigars/Backups').glob('*/whisky-and-cigars.vst3')
        if files(backup) != previous:
            raise ValueError('Incomplete backup')
        # All three module names have the same class ID. Exercise a rename
        # update with the previous Windows bundle and module layout.
        old = vst/'throat-riot.vst3'
        installed.rename(old)
        for module in (old/'Contents').glob('*-win/whisky-and-cigars.vst3'):
            module.rename(module.with_name(old.name))
        previous = files(old)
        run()
        backup, = (root/'whisky-and-cigars/Backups').glob('*/throat-riot.vst3')
        if old.exists() or files(backup) != previous:
            raise ValueError('Incomplete rename update')
        legacy = vst/'Rasp.vst3'
        legacy.mkdir()
        (legacy/'keep.txt').write_text('unknown content')
        before = files(root)
        run(False)
        if files(root) != before:
            raise ValueError('Setup modified a conflicting installation')
        print('Verified clean install, upgrade, backup and duplicate protection:', digest)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path)
    parser.add_argument('bundle', type=Path)
    args = parser.parse_args()
    check(args.directory, args.bundle)
