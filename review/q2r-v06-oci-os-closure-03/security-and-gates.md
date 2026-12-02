# V06 representative OCI and OS coverage

## Independent design review

The pre-acquisition review allowed preflight on the fixed linux/amd64 kube-state-metrics 2.20.0 candidate from the prior set of 21 images. MASTER POLICY v16.0 §29–33 retains real representative coverage and separate B03/V07 qualification for individual artifacts. This review retains the prior eleven cases. A representative PASS would still require the complete verified OCI layout, the squashed overlay, real distribution and installed-package data, Go binary/module identity, every applicable safe cataloger, fixed-SBOM matching, and a repeat. The fixed Dockerfile describes its Debian 13 Distroless and Go build intent. Real inventory remains mandatory. The existing Ubuntu OpenSSH positive/fixed pair retains its separate role as the OS matching control.

The frozen matrix and pins are recorded separately from the predecessor's acceptance matrix. The fixed manifest binds 14 gzip layers and their config Diff IDs. Each compressed SHA-256 and size is a separate pin from its uncompressed Diff ID. No release, trust exception, or artifact adoption follows from this design review.

## Actual stop

All 13 smaller layers matched their compressed pins and totaled 811,889 bytes. Layers at manifest indexes 0 and 1 passed the bounded header and Diff ID check. At zero-based index 2 the read-only, offline header check returned UNSAFE_LINK. The relative entry usr/share/zoneinfo/localtime contains an absolute symlink target /etc/localtime. Its compressed hash, size, Diff ID and exact rejected header were confirmed by a targeted header-only read. This was an actual finding on the fixed subject. Header inspection extracted zero files.

The 18,441,786-byte layer at index 13 was not requested. Safety remains unverified on the other retained layers beyond their transfer pins. No complete layer set, final overlay, OCI layout, Debian package database, Go identity, Cataloger receipt, SBOM or matching/repeat result was produced. Network none, no host credentials passed to the inspection process, zero effective capabilities and no Docker socket were measured for the header inspection. Planned limits and filesystem mounts applied only to this inspection and its capacity probe. The temporary OCI volume was cleaned without adding a complete layout.

The planned Syft 1.57.2 provider was OCI Directory, linux/amd64, Squashed. The preliminary allowlist was dpkg-db-cataloger and go-module-binary-cataloger, contingent on independently observed package surfaces. The effective OCI Cataloger set is unmeasured. Generic ar, deb-archive-cataloger, nested raw archive parsing, and SBOM-to-raw fallback remain prohibited. Grype would receive only the fixed SBOM. No Syft or Grype process was launched. No DB was hydrated, fetched, refreshed, or used for a new Case.

## Original Karpenter design candidate

The prior Karpenter stop involves absolute TAR Entry Names and separate RPM SQLite WAL conditions. The kube-state-metrics failure above involves an absolute symlink target. Keep the existing Guard and require a separately reviewed contract before any new Karpenter run.

Use fixed Syft 1.57.2 with Stereoscope 0.4.2 at commit 61e46aa6b120bc8f09130a3d03baf3bad09befd6, tree 7fa29883f8a45273289fd0fbc85931ba11b1565f. Independently trace OCI Directory to the indexed virtual resolver and Cataloger reads. Any proposed support for rooted TAR Entry Names has to prove an unambiguous virtual-root mapping, with no route to host path resolution, generic archive extraction or permission changes. Preserve original layer bytes and enforce bounded in-image link resolution. Require exact whiteout and opaque directory behavior, reject traversal, external or malformed links, link cycles, special entries and ambiguous overlays. Verify no host file reads or writes with a read-only host sentinel in isolated positive and negative synthetic tests. Prove the selected RPM and Go Catalogers cannot invoke forbidden archive parsers or a raw fallback.

Require agreement between the virtual overlay inventory and the independent cataloging of the same fixed RPM database, its associated WAL and SHM, including a sidecar-consistency witness, nonempty NEVRA identities and distribution metadata. Treat raw SQLite file presence alone as insufficient. This proposal supplies no executable Guard change and no acceptance evidence.

## Security dispositions and gates

- V06 remains HOLD with exit 1 and 9 PASS, 1 PARTIAL, 1 HOLD. COV-OS remains PARTIAL, with the retained Ubuntu control and no new real OS inventory. COV-OCI remains HOLD.
- F11 closes the retained axios metadata linkage only. Bundle-direct cataloging and whole-Action dependency coverage remain unestablished. F09's historical per-Case timing and config evidence limitation and F10's missing historical per-repeat tuples remain.
- Raw, nested, and general OCI analysis stay HOLD for blakesmith/ar. Karpenter and individual B03/V07 Chart/OCI qualification stay HOLD. Preserve B01 Blocking Security, A3 DAG NOT_TESTED, B06 classpath HOLD and B07 status.
- Technical acceptance and any publication are separate decisions. This commit is a local independent-review candidate.
