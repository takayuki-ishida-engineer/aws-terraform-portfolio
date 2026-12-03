# OCI absolute symlink target validation preparation

Status DESIGN_ONLY. Keep the fixed kube-state-metrics subject, existing Guard, acquired three Descriptors and 13 small Layers. No new Layer, full OCI Layout, Scanner or fixture execution. Absolute TAR Entry Names remain rejected, with the separate Karpenter TAR-name/RPM WAL case held.

## Fixed source path

- Syft 1.57.2 commit 1a72047fd46c72e0a12ee77e24b23d2316753d08. syft/source/sourceproviders/source_providers.go:29–56,59–73 contains generic alternative local/remote providers. Future execution must select the exact OCI Directory Provider and fail when it rejects. syft/source/stereoscopesource/image_source_provider.go:32–48,51–62 delegates specific provider and optional lazy layer squash. image_source.go:102–114 maps SquashedScope to NewFromContainerImageSquash. Exclude DeepSquashedScope and generic source fallback.
- Stereoscope 0.4.2 commit 61e46aa6b120bc8f09130a3d03baf3bad09befd6, tree 7fa29883f8a45273289fd0fbc85931ba11b1565f. The retained OCI directory_provider.go:49–54,95–134 opens fixed Layout and verifies platform against Config. layer.go:149–204,214–299 stages bounded uncompressed TAR cache and indexes it. tar_index_entry.go:37–47 restricts file body access to a SectionReader over the already-indexed archive. Syft syft/internal/fileresolver/container_image_squash.go:38–78,148–174 resolves links and requests an exact image reference. file_catalog.go:101–112 uses the selected opener.
- Stereoscope pkg/filetree/filenode/filenode.go:77–93 returns an absolute target as a virtual path and joins relative targets to the virtual parent. The caller must guarantee it is passed only to a virtual lookup. The candidate requires a bounded virtual walk and an independently fixed cataloger/dispatch allowlist. The observed Source route still needs effective CLI/provider/caller and transitive Parser closure proof.
- pkg/image/symlink_overlay_test.go:16–89 supplies the upstream literal-path expectation. Upper /s/x replaces lower /s -> /t with an actual directory. No /t/x appears. Whiteout drops /s and /s/x while leaving /t. Preserve eager/lazy consistency and opaque-directory behavior. This test was read, not executed.

## Deferred test contract

| ID | Scope | Expected | Actual |
|---|---|---|---|
| P-ABS | Relative TAR link name and absolute Target to an in-image regular file | Exact virtual bytes and offset from indexed TAR, zero host decoy open/read/write | NOT_RUN |
| P-OVL | Upstream upper directory over lower absolute link, Whiteout, Opaque, separate eager/lazy routes | Upper entry preserves /s/x until whiteout, no /t/x, lower /t survives, opaque removes lower children only | NOT_RUN |
| N-NAME | Absolute TAR Entry Name, invalid/duplicate virtual key | Reject before resolver/cataloger | NOT_RUN |
| N-LINK | Missing, cyclic, ambiguous, invalid-link type or above-root Target | Reject or explicit failure with no fallback/host access | NOT_RUN |
| N-HOST | Synthetic host path interference or disallowed inherited FD in controlled calibration | Observe blocked access and stop. Any reads or writes outside named input/cache/temp/output fail | NOT_RUN |
| N-PARSER | Unsupported media, selected-parser rejection, malformed SBOM | No generic file/Directory fallback, no raw .deb/ar, nested parser or alternate source provider | NOT_RUN |

Require verified no network, credentials or inherited input FDs, no added permissions, read-only input/root, and bounded anonymous temp allowed for layer cache only. Label cache writes by fixed file identity and size/DiffID. Reject names that turn into host payload materialization. Log PID/fd and resolved open/read/write ranges and file identity across exec/threads/children. Observer must account for dup, mmap, inherited descriptors and alternate I/O paths, or deny them explicitly. An unchanged sentinel indicates no observed write; read evidence needs event coverage and separation of image content from a harmless host decoy.

## Observer feasibility

The existing strace ran a harmless /bin/true child in the current Cloud process with CapEff=0, NoNewPrivs=1, Seccomp=2, no privileges or permissions added. Exit 0; observed openat, read and pread64 with FD path attribution. This establishes current parent/child read-observation capability only. The future OCI launcher profile, exact file-write capture, complete FD coverage and negative observer calibration remain NOT_TESTED. If that profile blocks tracing, keep the Guard and require preapproved read-only resolver-level open/read auditing plus independently enforced namespace/file allowlisting and a separately authorized observation method. Do not relax the launcher.

Raw traces and fixed upstream source stay in private scratch; receipt contains hashes and source coordinates.
