# OCI Observer coverage boundary

The preceding OBS-01 receipt was reused by fixed reference only. OBS-02 was blocked by Cloud sandbox ENOSPC before the approved OCI launcher started. OBS-03 is expected only. No new trace exists, so no trace SHA-256, size or holder applies. Observer, launcher and tracee exits remain unmeasured independently of Cloud tool exit 101.

Prospective strace 6.13 with descendant tracking -f and FD attribution -y records file/process/descriptor/memory syscalls. Keep tracee self-status, exact terminal event and Observer exit distinct. Require separate verification of open/openat/openat2, read/pread/readv, write/pwrite, dup variants, exec, fork/clone and mmap in the exact profile before coverage claims. File-backed mmap can access bytes without read. Track resolved inode/FD/mappings or forbid mmap for payload and decoys. Loader mappings of the fixed trusted tools are separate. Trace or deny sendfile/splice, inherited FDs, io_uring and other asynchronous/already-open paths.

Require PID generation/FD reuse handling, ancestor attribution, pairing of unfinished/resumed calls, completion and child exits, and fail closed on truncation or ambiguous events. The prepared representative harness checks terminal/path observations and synthetic record faults; it does not prove general completeness or actual kernel failure delivery. Sentinel digest detects mutation. Read denial needs a failed access event plus enforced path/input boundaries.

No retry under identical conditions, neither launcher nor Guard altered. No real OCI Image or Layer, no Syft/Grype and no fixture were run. Staged code remains private scratch. Prior Descriptors/Layers remain intact.
