"""在 macOS 当前登录会话内，保存讲义后自动刷新进度。"""
import argparse
import os
import plistlib
import subprocess
from pathlib import Path

from progress import PATH, refresh


def watch(path, stop=False):
    root = path.parent.parent
    domain = f'gui/{os.getuid()}'
    label = f'local.study-progress.{root.stat().st_ino}'
    target = f'{domain}/{label}'
    config = root / 'tmp' / f'{label}.plist'
    if subprocess.run(['launchctl', 'print', target], stdout=subprocess.DEVNULL,
                      stderr=subprocess.DEVNULL).returncode == 0:
        subprocess.run(['launchctl', 'bootout', target], check=True)
    if stop:
        config.unlink(missing_ok=True)
        return
    refresh(path)
    config.parent.mkdir(exist_ok=True)
    config.write_bytes(plistlib.dumps({
        'Label': label,
        'WatchPaths': [str(path)],
        'ProgramArguments': ['/usr/bin/python3', str(root / 'scripts/progress.py')],
        'ThrottleInterval': 2,
    }))
    subprocess.run(['launchctl', 'bootstrap', domain, str(config)], check=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--stop', action='store_true', help='停止监听')
    watch(PATH, stop=parser.parse_args().stop)
