"""Check Windows architecture, VST3 entry points and deployment dependencies."""
from pathlib import Path
import sys
import pefile


def verify(file, arch, version=None):
    with pefile.PE(str(file), fast_load=True) as pe:
        module = Path(file).suffix.lower() == '.vst3'
        directories = ['LOAD_CONFIG']
        if module:
            directories.extend(['EXPORT', 'IMPORT', 'RESOURCE'])
        pe.parse_data_directories(directories=[
            pefile.DIRECTORY_ENTRY['IMAGE_DIRECTORY_ENTRY_' + name] for name in directories])
        config = getattr(pe, 'DIRECTORY_ENTRY_LOAD_CONFIG', None)
        hybrid = bool(config and getattr(config.struct, 'CHPEMetadataPointer', 0))
        machine = pe.FILE_HEADER.Machine
        print(file,hex(machine),'hybrid',hybrid)
        if pe.OPTIONAL_HEADER.Magic != pefile.OPTIONAL_HEADER_MAGIC_PE_PLUS or (
                machine, hybrid) != {'x86_64': (0x8664,False), 'arm64': (0xAA64,False),
                                     'arm64ec': (0x8664,True)}[arch]:
            raise ValueError('architecture mismatch')
        if not module:
            return
        if not pe.is_dll():
            raise ValueError(f'Not a DLL: {file}')
        if version:
            info = getattr(pe, 'VS_FIXEDFILEINFO', [])
            if len(info) != 1:
                raise ValueError(f'Missing module version in {file}')
            ms, ls = info[0].FileVersionMS, info[0].FileVersionLS
            if (ms >> 16, ms & 65535, ls >> 16, ls & 65535) != (*map(int,version.split('.')), 0):
                raise ValueError(f'Expected version {version} in {file}')
        entries = {s.name for s in pe.DIRECTORY_ENTRY_EXPORT.symbols}
        missing = {b'GetPluginFactory',b'InitDll',b'ExitDll'} - entries
        if missing:
            raise ValueError(f'Missing VST3 exports: {sorted(missing)}')
        libraries = {entry.dll.decode('ascii').lower() for entry in pe.DIRECTORY_ENTRY_IMPORT}
    print('VST3 dependencies:',', '.join(sorted(libraries)))
    # Whisky and Cigars uses the static MSVC runtime. Review new dependencies explicitly
    # before shipping builds for systems without developer tools.
    unexpected=libraries-{'dwmapi.dll','gdi32.dll','shlwapi.dll','opengl32.dll',
                          'kernel32.dll','user32.dll','shell32.dll'}
    if unexpected:
        raise ValueError(f'Unreviewed dependencies: {sorted(unexpected)}')


if __name__ == '__main__':
    for binary in sys.argv[2:]:
        verify(binary,sys.argv[1])
