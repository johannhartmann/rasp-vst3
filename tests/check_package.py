"""Verify the ZIP includes only the expected binaries, notices and documentation."""
import argparse
import re
from hashlib import sha256
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from check_resources import EXPECTED, inventory
from check_pe import verify


def verify_zip(archive, sources):
    files = {'whisky-and-cigars.vst3/Contents/Resources/'+name for name in EXPECTED}
    files.update({'README.md','WINDOWS.md','CHANGELOG.md','LICENSE','scripts/install.ps1'})
    binaries = {}
    for arch,bundle in sources.items():
        module = f'Contents/{arch}-win/whisky-and-cigars.vst3'
        verify(bundle/module,arch)
        binaries['whisky-and-cigars.vst3/'+module] = bundle/module
    files.update(binaries)
    expected_hash = sha256(archive.read_bytes()).hexdigest()
    sums = archive.with_name('SHA256SUMS').read_text(encoding='utf-8').split()
    if sums != [expected_hash,archive.name]:
        raise ValueError('Manifest mismatch')
    with ZipFile(archive) as z:
        if sorted(z.namelist())!=sorted(files) or z.testzip() is not None:
            raise ValueError('Bad package inventory')
        for name in files:
            if name in binaries:
                source=binaries[name]
            elif name.startswith('whisky-and-cigars.vst3/'):
                source=sources['x86_64']/name.removeprefix('whisky-and-cigars.vst3/')
            elif name in ('README.md','WINDOWS.md','CHANGELOG.md'):
                # The test report and changelog may advance after packaging.
                doc = z.read(name).decode('utf-8')
                if not doc.strip():
                    raise ValueError(f'Empty documentation {name}')
                if name == 'README.md':
                    if '<!--' in doc or '## Windows' not in doc or '## Controls' not in doc:
                        raise ValueError('Incomplete packaged README')
                    for link in re.findall(r'\]\(([^)]+)\)', doc):
                        if not link.startswith('https://') and link not in files:
                            raise ValueError(f'Broken packaged README link: {link}')
                continue
            else:
                source=ROOT/name
            if z.read(name)!=source.read_bytes():
                raise ValueError(f'Changed file {name}')
    print('Verified',archive.name,expected_hash)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('bundle',type=Path)
    parser.add_argument('--archive',type=Path)
    parser.add_argument('--arm64',type=Path)
    parser.add_argument('--arm64ec',type=Path)
    args = parser.parse_args()
    if bool(args.arm64)!=bool(args.arm64ec):
        parser.error('Supply both Arm architectures together')
    sources={'x86_64':args.bundle}
    if args.arm64:
        sources.update(arm64=args.arm64,arm64ec=args.arm64ec)
    if args.archive:
        verify_zip(args.archive,sources)
    with TemporaryDirectory() as folder:
        base = Path(folder)
        bundle = base/'whisky-and-cigars.vst3'
        shutil.copytree(args.bundle,bundle)
        resources = bundle/'Contents'/'Resources'
        inventory(resources)
        cmd = [sys.executable,str(ROOT/'scripts/package.py'),str(bundle)]
        if args.arm64:
            # x64 and EC both identify as 0x8664. Verify that even an x64
            # module placed at the correct EC path is rejected.
            wrong=base/'incorrect'/'whisky-and-cigars.vst3'
            shutil.copytree(args.arm64ec,wrong)
            shutil.copyfile(bundle/'Contents/x86_64-win/whisky-and-cigars.vst3',wrong/'Contents/arm64ec-win/whisky-and-cigars.vst3')
            swapped=cmd+['--arm64',str(args.arm64),'--arm64ec',str(wrong),'--out',str(base/'swapped')]
            result=subprocess.run(swapped,capture_output=True)
            if not result.returncode or b'architecture mismatch' not in result.stderr or list((base/'swapped').glob('*.zip')):
                raise AssertionError('Expected rejection of x64 posing as Arm64EC')
            print('Rejected misplaced x64 DLL in EC path')
            cmd+=['--arm64',str(args.arm64),'--arm64ec',str(args.arm64ec)]
        try:
            verify(bundle/'Contents/x86_64-win/whisky-and-cigars.vst3','x86_64','99.99.99')
        except ValueError as exc:
            if 'Expected version' not in str(exc):
                raise
        else:
            raise AssertionError('Mismatched module version accepted')
        cmd+=['--out']
        subprocess.run(cmd+[str(base/'clean')],check=True)
        verify_zip(next((base/'clean').glob('*.zip')),sources)
        (resources/'unwanted.wav').write_bytes(b'Not a recording')
        failed = subprocess.run(cmd+[str(base/'rejected')],capture_output=True)
        if not failed.returncode or b'unwanted.wav' not in failed.stderr or list((base/'rejected').glob('*.zip')):
            raise AssertionError('Unexpected resource did not prevent packaging')
        print('Rejected extra file before ZIP creation')


if __name__=='__main__':
    main()
