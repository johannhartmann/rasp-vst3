"""Exercise the release commands without invoking a signing service."""
import argparse
import json
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch, call

SCRIPTS = Path(__file__).resolve().parents[1]/'scripts'
sys.path.insert(0,str(SCRIPTS))
from windows_signing import options, signing_options, sign_module


class SigningTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.file = self.root/'module test.vst3'
        self.parser = argparse.ArgumentParser()
        options(self.parser)
        self.parser.set_defaults(arm64=True,arm64ec=True)
        self.timestamp = ['--timestamp','http://timestamp.acs.microsoft.com']
        self.local = ['--cert','AB'*20,*self.timestamp]
        dll = self.root/'client test.dll'
        dll.touch()
        self.meta = self.root/'profile.json'
        self.cloud = ['--dlib', str(dll),'--metadata', str(self.meta),*self.timestamp]
        self.profile = dict(Endpoint='https://eus.codesigning.azure.net',
                            CodeSigningAccountName='example', CertificateProfileName='example')

    def config(self, args):
        return signing_options(self.parser.parse_args(args))

    def test_require_complete_inputs(self):
        self.assertIsNone(self.config([]))
        for args in (self.local[:2],self.timestamp,self.cloud,self.cloud[2:],
                     ['--cert','',*self.timestamp],['--cert','invalid',*self.timestamp],
                     [*self.local,'--metadata','unrelated'],[*self.local[:2],'--timestamp','file:///local']):
            with self.subTest(args=args), self.assertRaises(ValueError):
                self.config(args)
        for profile in ({},dict(self.profile,Endpoint='https://example.com')):
            self.meta.write_text(json.dumps(profile))
            with self.assertRaises(ValueError):
                self.config(self.cloud)
        self.parser.set_defaults(arm64ec=False)
        with self.assertRaises(ValueError):
            self.config(self.local)

    @patch('windows_signing.subprocess.run')
    def test_providers(self, run):
        self.meta.write_text(json.dumps(self.profile))
        for args, provider in [(self.local,['/sha1','AB'*20]),
                               (self.cloud,['/dlib',self.cloud[1],'/dmdf',self.cloud[3]])]:
            run.reset_mock()
            sign_module(self.file,self.config(args))
            self.assertEqual(run.call_args_list,[
                call(['signtool.exe','sign','/fd','SHA256','/tr',self.timestamp[1],'/td','SHA256',
                      *provider,str(self.file)],check=True),
                call(['signtool.exe','verify','/pa','/all','/tw',str(self.file)],check=True)])

    def test_reject_timestamp_warning_before_zip(self):
        source = self.root/'input'
        for arch in ('x86_64','arm64','arm64ec'):
            path = source/'Contents'/(arch+'-win')/'whisky-and-cigars.vst3'
            path.parent.mkdir(parents=True)
            path.touch()
        (source/'Contents'/'Resources').mkdir()
        output = self.root/'output'
        argv = [str(SCRIPTS/'package.py'),str(source),'--arm64',str(source),
                '--arm64ec',str(source),'--out',str(output),*self.local]
        with patch.object(sys,'argv',argv), patch('check_resources.inventory'), patch('check_pe.verify') as check, \
                patch('windows_signing.subprocess.run',side_effect=[None,subprocess.CalledProcessError(2,'verify')]), \
                self.assertRaises(subprocess.CalledProcessError):
            runpy.run_path(argv[0])
        self.assertEqual(check.call_count,3)
        self.assertTrue(output.is_dir())
        self.assertFalse(list(output.glob('*.zip')))
        self.assertFalse((output/'SHA256SUMS').exists())


if __name__ == '__main__':
    unittest.main()
