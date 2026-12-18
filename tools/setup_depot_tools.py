#!/usr/bin/env python3
"""Ensure the active depot_tools checkout and environment match WebX requirements."""

import argparse
import os
import re
import shlex
import shutil
import subprocess
import sys
from pathlib import Path


def format_cmd(cmd):
  if os.name == 'nt':
    return subprocess.list2cmdline(cmd)
  return shlex.join(cmd)


def run_cmd(cmd, **kwargs):
  print('+ ' + format_cmd(cmd), flush=True)
  return subprocess.run(cmd, **kwargs)


def check_windows_env():
  if sys.platform != 'win32':
    return
  if os.environ.get('DEPOT_TOOLS_WIN_TOOLCHAIN') != '0':
    raise RuntimeError(
        'DEPOT_TOOLS_WIN_TOOLCHAIN must be set to 0 before running `gclient sync`.\n'
        'A pre_deps_hooks subprocess cannot propagate environment variables back to\n'
        'the parent gclient process, so src/DEPS\'s win_toolchain hook would fail\n'
        'trying to download Google\'s internal Visual Studio toolchain.\n\n'
        'Set it in your current terminal and re-run `gclient sync`:\n'
        '  CMD:\n'
        '    set DEPOT_TOOLS_UPDATE=0\n'
        '    set DEPOT_TOOLS_WIN_TOOLCHAIN=0\n'
        '  PowerShell:\n'
        '    $env:DEPOT_TOOLS_UPDATE="0"\n'
        '    $env:DEPOT_TOOLS_WIN_TOOLCHAIN="0"\n'
        'Or persist for future terminals via `setx DEPOT_TOOLS_WIN_TOOLCHAIN 0` '
        'and open a new terminal.'
    )


def find_depot_tools_dir():
  gclient = shutil.which('gclient')
  if not gclient:
    raise RuntimeError(
        'Could not locate `gclient` on PATH. Ensure depot_tools is on PATH.'
    )
  depot_tools_dir = Path(gclient).resolve().parent
  if not (depot_tools_dir / '.git').exists():
    raise RuntimeError(
        f'Active depot_tools directory is not a git repository: {depot_tools_dir}'
    )
  return depot_tools_dir


def get_head_revision(repo_dir):
  return subprocess.check_output(
      ['git', '-C', str(repo_dir), 'rev-parse', 'HEAD'],
      text=True,
  ).strip().lower()


def checkout_depot_tools_revision(depot_tools_dir, target_revision):
  actual = get_head_revision(depot_tools_dir)
  if actual == target_revision:
    print(
        f'depot_tools ({depot_tools_dir}) is already at {target_revision}.',
        flush=True,
    )
    return False

  print(
      f'Switching depot_tools ({depot_tools_dir}) from {actual} to {target_revision}...',
      flush=True,
  )
  has_commit = (
      subprocess.run(
          [
              'git',
              '-C',
              str(depot_tools_dir),
              'cat-file',
              '-e',
              f'{target_revision}^{{commit}}',
          ],
          stdout=subprocess.DEVNULL,
          stderr=subprocess.DEVNULL,
      ).returncode
      == 0
  )
  if not has_commit:
    fetch_res = run_cmd(
        ['git', '-C', str(depot_tools_dir), 'fetch', 'origin', target_revision],
        check=False,
    )
    if fetch_res.returncode != 0:
      run_cmd(['git', '-C', str(depot_tools_dir), 'fetch', 'origin'], check=True)

  run_cmd(
      ['git', '-C', str(depot_tools_dir), 'checkout', '--detach', target_revision],
      check=True,
  )

  new_head = get_head_revision(depot_tools_dir)
  if new_head != target_revision:
    raise RuntimeError(
        f'Expected depot_tools HEAD {target_revision}, got {new_head}.'
    )
  return True


def disable_depot_tools_auto_update(depot_tools_dir):
  sentinel = depot_tools_dir / '.disable_auto_update'
  if not sentinel.exists():
    toggle_script = depot_tools_dir / 'update_depot_tools_toggle.py'
    if toggle_script.is_file():
      run_cmd([sys.executable, str(toggle_script), '--disable'], check=True)
    else:
      sentinel.write_text(
          'Disabled by src/webx/tools/setup_depot_tools.py\n',
          encoding='utf-8',
      )
  if os.environ.get('DEPOT_TOOLS_UPDATE') != '0':
    print(
        'Note: DEPOT_TOOLS_UPDATE is not 0; disabled depot_tools self-update '
        f'via {sentinel}.',
        flush=True,
    )


def expected_win_bootstrap_name(depot_tools_dir):
  manifest_name = (
      'manifest_bleeding_edge.txt'
      if (depot_tools_dir / '.bleeding_edge').exists()
      else 'manifest.txt'
  )
  manifest_path = depot_tools_dir / 'bootstrap' / manifest_name
  if not manifest_path.is_file():
    return None
  for line in manifest_path.read_text(encoding='utf-8', errors='ignore').splitlines():
    if 'cpython3/' in line and 'version:' in line:
      version = line.split('version:', 1)[1].strip()
      if version:
        return f"bootstrap-{version.replace('.', '_')}_bin"
  return None


def is_win_tools_ready(depot_tools_dir):
  bootstrap_name = expected_win_bootstrap_name(depot_tools_dir)
  if not bootstrap_name:
    return False
  reldir_file = depot_tools_dir / 'python3_bin_reldir.txt'
  if not reldir_file.is_file():
    return False
  reldir = reldir_file.read_text(encoding='utf-8', errors='ignore').strip()
  if not reldir.replace('/', '\\').startswith(bootstrap_name + '\\'):
    return False
  python_exe = depot_tools_dir / reldir / 'python3.exe'
  return python_exe.is_file() and (depot_tools_dir / 'git.bat').is_file()


def run_win_tools_bootstrap(depot_tools_dir, force=False):
  if sys.platform != 'win32':
    return
  if not force and is_win_tools_ready(depot_tools_dir):
    print('depot_tools Windows bootstrap tools are already up to date.', flush=True)
    return

  win_tools_bat = depot_tools_dir / 'bootstrap' / 'win_tools.bat'
  if not win_tools_bat.is_file():
    raise RuntimeError(f'Missing bootstrap script: {win_tools_bat}')

  env = os.environ.copy()
  env['DEPOT_TOOLS_UPDATE'] = '0'
  env['DEPOT_TOOLS_WIN_TOOLCHAIN'] = '0'
  run_cmd(['cmd.exe', '/d', '/c', 'call', str(win_tools_bat)], env=env, check=True)


def main(argv):
  parser = argparse.ArgumentParser(description=__doc__)
  parser.add_argument(
      '--revision',
      required=True,
      help='Expected 40-character git commit SHA for depot_tools.',
  )
  parser.add_argument(
      '--force-win-tools',
      action='store_true',
      help='Always invoke depot_tools\\bootstrap\\win_tools.bat on Windows.',
  )
  args = parser.parse_args(argv)

  target_revision = args.revision.strip().lower()
  if not re.fullmatch(r'[0-9a-f]{40}', target_revision):
    raise ValueError(
        f'--revision must be a full 40-char lowercase git SHA: {args.revision!r}'
    )

  check_windows_env()
  depot_tools_dir = find_depot_tools_dir()
  switched = checkout_depot_tools_revision(depot_tools_dir, target_revision)
  disable_depot_tools_auto_update(depot_tools_dir)
  run_win_tools_bootstrap(depot_tools_dir, force=switched or args.force_win_tools)
  return 0


if __name__ == '__main__':
  try:
    sys.exit(main(sys.argv[1:]))
  except Exception as exc:
    sys.stderr.write(f'ERROR: {exc}\n')
    sys.exit(1)
