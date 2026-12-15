#!/usr/bin/env bash
# On the disposable Ubuntu runner. The guest has neither a network nor a host filesystem.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
scratch=$(mktemp -d)
trap 'rm -rf -- "$scratch"' EXIT
cd "$scratch"
package=$(apt-cache depends linux-image-generic | awk '/Depends: linux-image-[0-9].*-generic$/ {print $2}')
[[ "$package" =~ ^linux-image-[0-9][0-9a-z.-]+-generic$ ]]
apt-get download "$package" >&2
dpkg-deb -x linux-image-*.deb kernel
mkdir -p initramfs/dev
sudo mknod initramfs/dev/console c 5 1
gcc -std=c11 -Wall -Wextra -Werror -O2 -static "$here/console.c" -o initramfs/init
(cd initramfs && find . | cpio --quiet -o -H newc) | gzip -n > guest.gz
timeout 120s qemu-system-x86_64 -accel tcg -m 512M -cpu max -display none -vga std \
    -nic none -serial stdio -monitor none -no-reboot -kernel kernel/boot/vmlinuz-* \
    -initrd guest.gz -append 'console=ttyS0 quiet loglevel=0 panic=-1' > serial.txt
python3 -I - "$here" <<'PY'
from pathlib import Path
import datetime, json, hashlib, subprocess, sys
here = Path(sys.argv[1])
def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()
lines = Path('serial.txt').read_text(errors='replace').splitlines()
samples = [line[6:] for line in lines if line.startswith('E23VT ')]
if len(samples) != 1:
    raise ValueError(f"Guest did not supply one complete observation: {lines[-12:]}")
record = {
    'question': 'Q13.1', 'method': 'M13.2b', 'evidence': 'E23b',
    'utc': datetime.datetime.now(datetime.timezone.utc).isoformat(),
    'qemu': subprocess.check_output(['qemu-system-x86_64', '--version'], text=True).splitlines()[0],
    'package': next(Path('.').glob('linux-image-*.deb')).name,
    'sha256': {p.name:digest(p) for p in (here/'console.c', here/'console.sh',
                next(Path('kernel/boot').glob('vmlinuz-*')), Path('initramfs/init'))},
    'guest': json.loads(samples[0]), 'qemu_exit': 0,
}
print(json.dumps(record, indent=2))
PY
