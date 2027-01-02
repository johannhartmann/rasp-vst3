"""Only the faceplate and license files belong in VST3 Resources."""
import argparse
from hashlib import sha256
from pathlib import Path
import stat

ROOT = Path(__file__).resolve().parents[1]
OWN_FILES = {'LICENSE.txt': 'LICENSE', 'whisky-and-cigars.jpeg': 'plugin/whisky-and-cigars.jpeg',
             'NOTICES.txt': 'plugin/NOTICES.txt', 'DPF-LICENSE.txt': 'plugin/DPF-LICENSE.txt'}
EXPECTED = set(OWN_FILES) | {'FONT.txt','NanoVG.txt','Pugl/COPYING',
                            'Pugl/LICENSES/0BSD.txt','Pugl/LICENSES/ISC.txt','Pugl/LICENSES/MIT.txt'}


def inventory(folder):
    files = {}
    if not folder.is_dir():
        raise FileNotFoundError(folder)
    for path in [folder, *folder.rglob('*')]:
        attrs = getattr(path.lstat(), 'st_file_attributes', 0)
        if path.is_symlink() or attrs & stat.FILE_ATTRIBUTE_REPARSE_POINT:
            raise ValueError(f'Linked resource: {path}')
        if path.is_dir():
            continue
        key = path.relative_to(folder).as_posix()
        if key not in EXPECTED or not path.is_file() or path.stat().st_size==0:
            raise ValueError(f'Unexpected resource: {path}')
        files[key] = sha256(path.read_bytes()).hexdigest()
    if set(files)!=EXPECTED:
        raise ValueError(f'Missing resources: {sorted(EXPECTED-set(files))}')
    for key,source in OWN_FILES.items():
        if files[key]!=sha256((ROOT/source).read_bytes()).hexdigest():
            raise ValueError(f'Stale {key} in {folder}')
    return files


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('bundle', type=Path)
    args = parser.parse_args()
    for path,digest in sorted(inventory(args.bundle/'Contents'/'Resources').items()):
        print(digest,path)
