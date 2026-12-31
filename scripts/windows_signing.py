"""Build SignTool arguments without handling private key material."""
import json
from pathlib import Path
import re
import subprocess
from urllib.parse import urlsplit


def options(parser):
    source = parser.add_mutually_exclusive_group()
    source.add_argument('--cert', help='SHA-1 thumbprint in the personal certificate store')
    source.add_argument('--dlib', type=Path, help='Microsoft Artifact Signing client DLL')
    parser.add_argument('--metadata', type=Path, help='Artifact Signing profile JSON')
    parser.add_argument('--timestamp', help='RFC 3161 timestamp server URL')
    parser.add_argument('--signtool', type=Path, help='Explicit path to the Windows SDK SignTool')


def signing_options(args):
    if all(v is None for v in (args.cert, args.dlib, args.metadata, args.timestamp, args.signtool)):
        return None
    if not args.arm64 or not args.arm64ec or not args.timestamp:
        raise ValueError('Signing requires all architectures and a timestamp server')
    url = urlsplit(args.timestamp)
    if url.scheme not in ('http','https') or not url.hostname or url.username is not None:
        raise ValueError('Invalid timestamp URL')
    if args.cert is not None:
        if args.dlib or args.metadata or not re.fullmatch('[a-fA-F0-9]{40}',args.cert):
            raise ValueError('Supply only a 40-digit certificate thumbprint for local signing')
        provider = ['/sha1', args.cert]
    else:
        if not args.dlib or not args.metadata or not args.dlib.is_file() or not args.metadata.is_file():
            raise ValueError('Artifact Signing requires a client DLL and profile JSON')
        profile = json.loads(args.metadata.read_text(encoding='utf-8-sig'))
        keys = ('Endpoint','CodeSigningAccountName','CertificateProfileName')
        if not isinstance(profile,dict) or not all(isinstance(profile.get(k),str) and profile[k].strip() for k in keys):
            raise ValueError('Incomplete Artifact Signing profile')
        endpoint = urlsplit(profile['Endpoint'])
        if (endpoint.scheme != 'https' or not endpoint.hostname or
                not endpoint.hostname.endswith('.codesigning.azure.net') or endpoint.username is not None):
            raise ValueError('Expected an HTTPS Microsoft Artifact Signing regional endpoint')
        provider = ['/dlib', str(args.dlib.resolve()), '/dmdf', str(args.metadata.resolve())]
    tool = str(args.signtool.resolve(strict=True)) if args.signtool else 'signtool.exe'
    return tool, ['/fd','SHA256','/tr',args.timestamp,'/td','SHA256',*provider]


def sign_module(path, config):
    tool, flags = config
    filename = str(path.resolve())
    subprocess.run([tool,'sign',*flags,filename],check=True)
    # /tw makes a missing timestamp a warning. SignTool exit code 2 is fatal here.
    subprocess.run([tool,'verify','/pa','/all','/tw',filename],check=True)
