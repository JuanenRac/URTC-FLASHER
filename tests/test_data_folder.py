# =============================================================================
# URTC Flasher - what the person wrote stays when the program updates itself
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

CODE = """
import sys
from urtc_can import self_update
self_update.data_dir = lambda program_dir: __import__("pathlib").Path(sys.argv[1])
import flasher_config as config
print(*[getattr(config, name) for name in sys.argv[2:]], sep="\\n")
"""


class DataFolderTests(unittest.TestCase):
    def test_what_is_written_goes_to_the_data_folder_of_the_updater(self):
        names = ['FIRMWARE_FOLDER', 'LOGS_FOLDER', 'CONFIG_FILE_PATH']
        with tempfile.TemporaryDirectory() as folder:
            data = os.path.realpath(folder)
            run = subprocess.run([sys.executable, "-c", CODE, data, *names], cwd=ROOT, capture_output=True, text=True, encoding="utf-8", check=True)
            paths = run.stdout.split("\n")[: len(names)]
        for name, path in zip(names, paths):
            self.assertEqual(os.path.dirname(path), os.path.normpath(data), name)


if __name__ == "__main__":
    unittest.main()
