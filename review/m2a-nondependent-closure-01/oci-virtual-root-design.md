# OCI virtual-root design review

ACCEPT DESIGN DIRECTION WITH CONDITIONS. IMPLEMENTATION AND EXECUTION HOLD. Existing Guard remains in force. Karpenter has absolute TAR Entry Names and RPM WAL. The kube-state-metrics stop is an absolute symlink Target. Keep those failure records separate.

Fixed Syft 1.57.2 commit 1a72047fd46c72e0a12ee77e24b23d2316753d08 and Stereoscope 0.4.2 commit 61e46aa6b120bc8f09130a3d03baf3bad09befd6, tree 7fa29883f8a45273289fd0fbc85931ba11b1565f. The retained source digests are in the previously published residual source receipts.

- Stereoscope directory_provider.go:49–54,95–134 loads the OCI Layout, binds Config platform and invokes image.Read. Layer processing occurs upstream of Cataloger selection.
- layer.go:149–204,214–299,423–459,536–625 stages uncompressed layer bytes, calls NewTarIndex and indexes metadata and hardlink references. tar_index.go:28–73 indexes; tar_index_entry.go:37–47 returns a bounded SectionReader. metadata.go:58–71 carries original Linkname.
- union_filetree.go:23–76 merges Overlay and consumes Whiteout metadata. Syft container_image_squash.go:38–78,148–174 obtains image-only references and bounded contents through OpenReference / file_catalog.go:101–112. Fixed Syft redhat/cataloger.go:17–37 selects RPM DB locations. Stereoscope tarutil.go:135+ is a separate host file materialization function; exclude that route.
- Full dispatcher closure from effective Syft flags through transitive parser calls remains unproven. Require explicit OCI Directory, linux/amd64, Squashed and only independently proven Catalogers. Preserve no generic ar, deb-archive, nested raw or SBOM parse fallback.

Treat relative TAR Names, absolute TAR Names, relative and absolute symlink Targets, hardlink targets, virtual-root keys and host paths as distinct types. Preserve the exact raw bytes. Reject malformed names, traversal above root, duplicate canonical keys, non-directory ancestors, unsupported metadata and special nodes before cataloging. Absolute TAR Entry Names stay rejected; separate review must decide any future virtual-root normalization, uniqueness and equivalence. Resolve relative symlinks against their virtual parent and absolute targets against the virtual root. Hardlinks bind an eligible virtual regular-file inode using approved OCI semantics. Bound cycles, depth, offsets, sizes and reference count. Reject dangling, ambiguous and unsupported forward/cross-layer links. Validate Whiteout removal and Opaque lower-child suppression, preserving legitimate upper children. Verify compressed digest/size, Diff ID and cache budgets. The RPM DB/WAL/SHM set requires independent consistency and nonempty NEVRA reconciliation.

| Deferred fixture | Expected | Actual |
|---|---|---|
| Relative + absolute symlink to two image-only files, host decoy distinct | Exact virtual byte digests and zero host path reads/writes | NOT_RUN |
| Valid Overlay, Whiteout, Opaque and hardlink inode preservation | Exact final paths, reference IDs and bytes | NOT_RUN |
| Fixed complete RPM DB/WAL/SHM and mismatched sidecar | Nonempty exact distro/NEVRA tuple set for valid data; mismatch rejects | NOT_RUN |
| Traversal, normalized alias collision, malformed/special node | Reject before catalogers | NOT_RUN |
| Cycle, root escape, invalid hardlink, forbidden host resolution | Reject and attribute reason; zero host access | NOT_RUN |
| Corrupted pins, ceilings, forbidden dispatch, malformed SBOM | Fail closed without raw fallback | NOT_RUN |

Future measurement needs a deny-by-default namespace and a path/descriptor observer for open/read and mutation on the process tree, including inherited descriptor checks and resolved paths. Calibrate on a permitted synthetic file and a blocked synthetic decoy. An unchanged sentinel hash only detects mutation. Require read-event attribution, separation of layer-cache writes from payload materialization, and exact cataloger/dispatch evidence. Fixture definitions are Codex proposals awaiting independent design review.
