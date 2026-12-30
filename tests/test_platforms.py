"""Offline checks for platform selection, executable layouts and archive handling."""
from pathlib import Path
import tempfile
import importlib
from unittest import TestCase
from unittest.mock import patch
import io
import os
import sys
import tarfile
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'datvid/project'))
from workflows import platforms as api
from workflows import toolchain as tc

class PlatformTests(TestCase):
    def test_targets(self):
        for machine,arch in [('AMD64','x64'),('x86_64','x64'),('aarch64','arm64'),('arm64','arm64')]:
            for system,label in [('Windows','win'),('Darwin','darwin'),('Linux','linux')]:
                self.assertEqual(api.target(system,machine),(label,arch))
                ext={'Windows':'zip','Darwin':'tar.gz','Linux':'tar.xz'}[system]
                name='node-v22.22.0-'+label+'-'+arch+'.'+ext
                manifest='f'*64+'  dummy\n'+'0'*64+'  '+name+'\r\n'
                self.assertEqual(api.node_release(manifest,label,arch),('0'*64,name))
                if label!='win':
                    self.assertEqual(api.ff_packages(label,arch),
                        [f'@ffmpeg-installer/{label}-{arch}',f'@ffprobe-installer/{label}-{arch}'])
    def test_no_wrong_platform(self):
        with self.assertRaises(ValueError):api.target('Linux','ppc64')
        with self.assertRaises(ValueError):api.node_release('0'*64+'  node-v22.9.0-darwin-x64.tar.gz','darwin','arm64')
    def test_tar(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            for ext in ('xz','gz'):
                prefix='node-v22.1.0-test'
                archive=root/(prefix+'.tar.'+ext)
                with tarfile.open(archive,'w:'+ext) as t:
                    for path in ('bin/node','lib/node_modules/npm/bin/npm-cli.js','lib/node_modules/npm/bin/npx-cli.js'):
                        item=tarfile.TarInfo(prefix+'/'+path);item.size=4
                        t.addfile(item,io.BytesIO(b'test'))
                bundle=root/ext
                if os.name=='nt':
                    with patch.object(Path,'symlink_to') as link:
                        api.unpack_node(archive,bundle,archive.name)
                        self.assertEqual(link.call_count,2)
                else:
                    api.unpack_node(archive,bundle,archive.name)
                    self.assertTrue(os.access(bundle/'bin/npm',os.X_OK))
                    self.assertTrue((bundle/'bin/npx').is_file())
                self.assertEqual((bundle/'bin/node').read_bytes(),b'test')
    def test_reject_traversal(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            with tarfile.open(root/'test.tar.gz','w:gz') as t:
                t.addfile(tarfile.TarInfo('test/lib/node_modules/npm/../../../unwanted'))
            with self.assertRaisesRegex(ValueError,'Invalid Node'):
                api.unpack_node(root/'test.tar.gz',root/'out','test.tar.gz')
    def test_posix_pair(self):
        for system in ('darwin','linux'):
            with tempfile.TemporaryDirectory() as temp:
                dest=Path(temp)/'ffmpeg'
                def run(cmd):
                    if cmd[1]=='install':
                        prefix=Path(cmd[3])
                        for name,pkg in zip(('ffmpeg','ffprobe'),cmd[-2:]):
                            f=prefix/'node_modules'/pkg/name
                            f.parent.mkdir(parents=True)
                            f.write_bytes(b'test')
                with patch('shutil.which',return_value='/usr/bin/npm'):
                    api.install_ffmpeg_posix(Path(temp),dest,system,'arm64',run)
                self.assertEqual(sorted(p.name for p in dest.iterdir()),['ffmpeg','ffprobe'])
    def test_archive_checksum(self):
        with tempfile.TemporaryDirectory() as tmp:
            def fake(url,out):
                out.write_bytes(b'0'*64 if url.endswith('.sha256') else b'wrong')
            with patch.object(tc,'target',return_value=('win','x64')),patch.object(tc,'TOOLS',Path(tmp)),patch.object(tc,'download',side_effect=fake):
                with self.assertRaisesRegex(ValueError,'Checksum failed'):tc.portable('ffmpeg')
