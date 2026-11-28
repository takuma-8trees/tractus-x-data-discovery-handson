"""Validate the architecture explicitly selected by the reader."""
import json
import os
import platform
import subprocess


def normalize(value):
    aliases = {'aarch64': 'arm64', 'arm64': 'arm64', 'x86_64': 'amd64', 'amd64': 'amd64'}
    if value not in aliases:
        raise ValueError(f'Unsupported CPU architecture: {value}')
    return aliases[value]


def native_arch():
    if platform.system() != 'Linux':
        raise ValueError('Run this lab in Linux, for example an Ubuntu WSL terminal.')
    return normalize(platform.machine())


def deployment_arch():
    selected = os.environ.get('LAB_ARCH')
    if selected not in {'arm64', 'amd64'}:
        raise ValueError('Select a deployment procedure: LAB_ARCH=arm64 or LAB_ARCH=amd64.')
    local = native_arch()
    server = json.loads(subprocess.check_output(
        ['docker', 'info', '--format', '{{json .}}'], text=True, timeout=30))
    remote = normalize(server['Architecture'])
    if server['OSType'] != 'linux' or remote != local or selected != local:
        raise ValueError(f'Selected {selected}; Linux terminal {local}; Docker {remote}. Choose the matching procedure.')
    return selected


if __name__ == '__main__':
    try:
        print(deployment_arch())
    except (ValueError, subprocess.SubprocessError) as error:
        raise SystemExit(str(error))
