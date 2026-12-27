from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import os
import shutil
import subprocess
import zipfile

import pytest

from minecraft_playden.downloads import safe_path
from minecraft_playden.fabric_remap import HELPER


def test_parallel_asset_creation(tmp_path):
    root = tmp_path / 'Playden Test'
    root.mkdir()

    def create(index):
        name = f'assets/objects/{index % 16:02x}/{index:040x}'
        target = safe_path(root, name)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.touch()
        assert target == root / name

    with ThreadPoolExecutor(12) as pool:
        list(pool.map(create, range(256)))


@pytest.mark.parametrize('name', ['../outside', '/absolute', 'x/../../outside', 'C:/drive', r'..\outside'])
def test_escape_rejected(tmp_path, name):
    with pytest.raises(ValueError, match='Unsafe path'):
        safe_path(tmp_path, name)


def test_linked_shard_rejected(tmp_path):
    target = tmp_path / 'target'
    target.mkdir()
    root = tmp_path / 'assets'
    root.mkdir()
    link = root / 'shard'
    if os.name == 'nt':
        subprocess.run(['cmd', '/c', 'mklink', '/J', str(link), str(target)], check=True)
    else:
        link.symlink_to(target, target_is_directory=True)
    with pytest.raises(ValueError, match='Unsafe path'):
        safe_path(root, 'shard/asset')


@pytest.mark.skipif(not shutil.which('javac'), reason='Requires a JDK')
def test_java_mapping_resource_round_trip(tmp_path):
    archive = tmp_path / 'Playden Test %20 #! ü' / 'mapping.jar'
    archive.parent.mkdir()
    with zipfile.ZipFile(archive, 'w') as jar:
        jar.writestr('mappings/mappings.tiny', b'abc')
    probe = tmp_path / 'Probe.java'
    probe.write_text("""
import java.nio.file.Paths;
class Probe {
    public static void main(String[] args) throws Exception {
        try (var in = FabricRemap.mappingResource(Paths.get(args[0])).openStream()) {
            if (!new String(in.readAllBytes()).equals("abc")) throw new AssertionError();
        }
    }
}
""")
    subprocess.run(['javac', '--release', '11', '-d', str(tmp_path), str(HELPER), str(probe)], check=True)
    subprocess.run(['java', '-cp', str(tmp_path), 'Probe', str(archive)], check=True)
