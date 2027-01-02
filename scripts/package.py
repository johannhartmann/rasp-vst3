"""Assemble tested Whisky and Cigars bundles without altering the input files."""
import argparse
from hashlib import sha256
from pathlib import Path
import re
import shutil
import subprocess
from windows_signing import options, signing_options, sign_module
from zipfile import ZipFile, ZIP_DEFLATED
from check_pe import verify
from check_resources import inventory

root = Path(__file__).resolve().parents[1]
version = re.search(r'project\(whisky-and-cigars VERSION ([\d.]+)', (root/'CMakeLists.txt').read_text())[1]
parser = argparse.ArgumentParser()
parser.add_argument('x64',type=Path)
parser.add_argument('--arm64',type=Path)
parser.add_argument('--arm64ec',type=Path)
parser.add_argument('--out',type=Path,required=True,help='New output directory')
parser.add_argument('--installer', type=Path, metavar='MAKENSIS',
                    help='Also build a Windows setup executable with NSIS 3')
options(parser)
args = parser.parse_args()
arches={'x86_64':args.x64,'arm64':args.arm64,'arm64ec':args.arm64ec}
if bool(args.arm64)!=bool(args.arm64ec):
    parser.error('Supply both Arm architectures together')
if args.installer and not args.arm64:
    parser.error('The installer requires all three Windows architectures')
try:
    signing = signing_options(args)
except (ValueError,OSError) as exc:
    parser.error(str(exc))
args.out.mkdir(parents=True,exist_ok=False)
bundle = args.out/'whisky-and-cigars.vst3'
resources = bundle/'Contents'/'Resources'


source = args.x64/'Contents'/'Resources'
expected = inventory(source)
shutil.copytree(source,resources)
modules = {}
for arch, src in arches.items():
    if not src:
        continue
    if src!=args.x64 and inventory(src/'Contents'/'Resources') != expected:
        raise ValueError(f'{arch} resources differ')
    path = Path('Contents')/(arch+'-win')/'whisky-and-cigars.vst3'
    module=bundle/path
    module.parent.mkdir()
    shutil.copyfile(src/path,module)
    verify(module,arch,version)
    modules[arch] = module

# Validate the complete candidate before making the first signing request.
if signing:
    for arch, module in modules.items():
        sign_module(module, signing)
        verify(module,arch,version)

kind = 'Windows' if signing else ('Windows-unsigned' if args.arm64 else 'Windows-x64-unsigned')
archive = args.out/f'whisky-and-cigars-{version}-{kind}.zip'
with ZipFile(archive,'x',ZIP_DEFLATED) as z:
    for path in sorted(bundle.rglob('*')):
        if path.is_file():
            z.write(path,path.relative_to(args.out))
    readme = (root/'README.md').read_text(encoding='utf-8')
    readme = readme.split('## Build from source')[0]
    readme = re.sub(r'<!-- web -->.*?<!-- /web -->\n+', '', readme, flags=re.S)
    targets = 'x64, ARM64 and Arm64EC' if args.arm64 else 'x64'
    status = 'signed with Authenticode' if signing else 'unsigned'
    readme,count = re.subn(r'<!-- package-info -->.*?<!-- /package-info -->',
                            f'This {status} package contains Whisky and Cigars {version} for {targets}.',
                            readme,flags=re.S)
    if count!=1:
        raise ValueError('Missing or duplicated package information in README')
    readme += ('## Source and license\n\n'
               '[Source and build instructions](https://github.com/johannhartmann/whisky-and-cigars) · '
               '[Changelog](CHANGELOG.md) · [MIT](LICENSE) · '
               '[Third-party licenses](whisky-and-cigars.vst3/Contents/Resources/NOTICES.txt)\n')
    z.writestr('README.md', readme)
    for file in ('WINDOWS.md','CHANGELOG.md','LICENSE','scripts/install.ps1'):
        z.write(root/file,file)
with ZipFile(archive) as z:
    if z.testzip() is not None:
        raise ValueError('ZIP integrity check failed')
digest = sha256(archive.read_bytes()).hexdigest()
(args.out/'SHA256SUMS').write_text(f'{digest}  {archive.name}\n')
print(digest,archive)

if args.installer:
    dest = args.out / 'installer'
    dest.mkdir()
    setup = dest / f'whisky-and-cigars-{version}-{kind}-Setup.exe'
    subprocess.run([args.installer.resolve(strict=True), '/V2', '/WX',
                    f'/DVERSION={version}', f'/DBUNDLE={bundle.resolve()}',
                    f'/DOUTPUT={setup.resolve()}', root/'scripts/windows.nsi'], check=True)
    if signing:
        sign_module(setup, signing)
    digest = sha256(setup.read_bytes()).hexdigest()
    (dest/'SHA256SUMS').write_text(f'{digest}  {setup.name}\n', encoding='ascii')
    print(digest, setup)
