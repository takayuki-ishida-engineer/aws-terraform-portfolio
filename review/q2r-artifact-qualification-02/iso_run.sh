#!/bin/bash
# Isolation harness candidate for Q2R artifact qualification (Claude environment).
# Usage: iso_run.sh <ro_input_dir> <out_dir> <cpu_s> <as_mib> -- <cmd...>
# Controls: user+net+mount+pid namespaces with fresh /proc, no network (lo down),
# tmpfs masks over home/credential/temp paths, read-only nosuid/nodev input bind,
# writable output bind limited by RLIMIT_FSIZE, empty environment, rlimits
# (CPU, AS, FSIZE, NOFILE, NPROC-in-namespace via pid ns, CORE=0).
set -euo pipefail
IN=$(realpath "$1"); OUT=$(realpath "$2"); CPU=$3; ASMIB=$4; shift 4
[ "$1" = "--" ] && shift
exec env -i PATH=/usr/bin:/bin /usr/bin/unshare --user --map-root-user --net --mount --pid --fork --mount-proc \
  /bin/bash -c '
set -euo pipefail
IN=$1; OUT=$2; CPU=$3; ASMIB=$4; shift 4
mount -t tmpfs -o size=1m,mode=0755 none /mnt
mkdir /mnt/in /mnt/out
mount --bind "$IN" /mnt/in && mount -o remount,bind,ro,nosuid,nodev /mnt/in
mount --bind "$OUT" /mnt/out && mount -o remount,bind,nosuid,nodev /mnt/out
for p in /root /home /run /var/run /tmp /etc/ssl/private /var/lib/docker /var/run/docker.sock; do
  if [ -d "$p" ]; then mount -t tmpfs -o size=1m,mode=0755 none "$p"; fi
done
ulimit -t "$CPU"; ulimit -v $((ASMIB*1024)); ulimit -f 131072; ulimit -n 256; ulimit -c 0
cd /mnt/in
exec env -i PATH=/usr/bin:/bin HOME=/nonexistent TMPDIR=/mnt/out LANG=C.UTF-8 ISO_OUT=/mnt/out "$@"
' iso "$IN" "$OUT" "$CPU" "$ASMIB" "$@"
