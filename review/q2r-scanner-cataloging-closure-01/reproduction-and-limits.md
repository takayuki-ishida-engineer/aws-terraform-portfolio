# Scanner cataloging closure and retained limits

The fixed Syft Release was published on 2026-11-16T20:05:41Z and was used after its 14-day Age floor. The independently qualified Sigstore Python environment verified the signed checksum, fixed Archive, Fulcio, issuer, SAN, signed Source Repository Digest and Rekor proof. Three predeclared negative inputs failed at their intended controls. Linux amd64 ELF, Source Commit, and Apache-2.0 license were checked from the verified archive. The policy disposition is scoped to local qualification. The 296 compiled module entries and Go stdlib were queried for advisories, with existing exact component advisory and KEV evidence carried forward.

## Cataloger and isolation boundaries

- Go binary uses only `go-module-binary-cataloger` with full compiled symbol capture and remote license searches disabled.
- Installed Python uses `python-installed-package-cataloger`. The dpkg calibration uses `dpkg-db-cataloger`, which reads installed-package metadata flat files. It is separate from the banned `deb-archive-cataloger` that reaches `blakesmith/ar` with archive inputs.
- Java uses only `java-archive-cataloger`. The verified Lenses ZIP member is extracted as fixed JAR bytes, and no plugin is executed.
- Generic nested traversal defaults to depth zero. When enabled elsewhere, the generic extractor handles ZIP, TAR and compressed TAR. An OCI filesystem can expose Debian archives to unsafe selectors. The OCI route has no run in this candidate.

The first catalog trial asked to remove `archive-cataloger`, which was unregistered with nesting disabled. The corrected run used an exact runtime selection with explicit removals of `deb-archive-cataloger` and the automatic `file` tag. Actual package records name only the fixed cataloger for that subject. The retained Syft JSON stores locations, PURLs, distro context and Go symbols. The published candidate supplies its digests rather than its bodies. [Fixed selector](https://github.com/anchore/syft/blob/1a72047fd46c72e0a12ee77e24b23d2316753d08/cmd/syft/internal/options/cataloger_selection.go) · [Fixed generic extractor](https://github.com/anchore/syft/blob/1a72047fd46c72e0a12ee77e24b23d2316753d08/internal/archive/extract.go) · [Nested tasks](https://github.com/anchore/syft/blob/1a72047fd46c72e0a12ee77e24b23d2316753d08/internal/task/archive_tasks.go)

Grype runs separately, with readonly root, readonly fixed SBOMs, zero inherited credentials, network none and bounded temporary files. No target binary data, JAR, OCI layers or archives other than the fixed DB are mounted for Grype. Only the exact candidate SBOM set and capture SHA-256 values are admitted. Matching uses an explicit `sbom:` URI with only the file provider, and the literal fallback path does not exist. The revised gate additionally requires the exact Syft schema identity. The original SPDX guard is unchanged. Temporary containers and images are removed with the approved launcher.

The retained DB identity v6.1.10, Built 2026-12-02T06:27:14Z, remained within age. Matching staged the same archive in dedicated temporary storage and validated the original and hydrated digests. There was no newer DB acquisition, automatic update, or repeat of the accepted DB negatives. For reproduction use the fixed launcher, signed archive and catalog inputs named by their digest, the exact inputs in each pre-run matrix, and the separation in these scripts. The synthetic Ubuntu result intentionally fails on missing expected CVE. Use a qualified real inventory and compare the fixed DB distribution namespace/advisory before another attempt.

## Publication

Review artifacts contain original authored harnesses, metadata-only receipts and fixed source links. No third-party binary, key, trust data, raw SBOM, archive, database or handover body is included. Catalog and staging sources are recorded even where their tests stopped. Existing B01, A3, B06, Chart/OCI and source candidate remain unchanged.
