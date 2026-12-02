# Reproduction and availability

Use fixed predecessor e5666372cceb50c156c841f9563fb3335bf45f16, tree bdbe7bf87ed15dec41d4681f17eb3375e46e9ba7. Its review/q2r-v06-residual-closure-02/ records are fixed references. Current review sources and receipts are local. The original three descriptors and thirteen retained layers have private scratch copies; the original public acquisition paths and pins are recorded in design-and-pins.json. The remaining layer is not held by this task, and a full layout or durable full copy never existed here. No private original is included in the candidate.

Use the prior qualified Docker launcher for the two header-only entries. Mount the recorded design, the selected script, isolation.py and a phase file containing 'small' into /mnt/in read-only. Mount small layers by bare digest under /mnt/small read-only. Run Python without inherited environment, with --network none, no credentials, a read-only root, no Docker socket, zero capabilities, and bounded memory/output. Run the recorded layer-preflight.py through this entry point. Compare small-safety.json, whose two fully checked layers precede the expected refusal. For additional review only, the recorded diagnose-link.py reads the denied layer's TAR headers and hash in the same isolation. The header checks do not authorize the full mode in layer-preflight.py under the current Decision.

The retained npm archive is pinned by the predecessor's axios-bundle-binding.json, the Action files by action-git-tree-binding.json, and the private Syft capture by new-catalog-receipts.json and axios-match-results.jsonl. Source acquisition can be independently located from the predecessor receipts and its fixed Action reference. The prior SBOM and matching receipts are distinct. The private SBOM is retained in prior scratch and has no official external download. The predecessor OCI raw layers and transient DB are not made available by this task. Freshness applies to the prior axios execution timestamp only.

From this directory, the recorded F11 checks were run as follows. Supply the previously retained residual workspace and Action checkout, with no downloads and no Scanner launches.

```sh
python3 -B test-f11.py
python3 -B -O test-f11.py
python3 -B f11-binding.py <retained-residual-workspace> <retained-action-source>
```

Save the predecessor's v06-supplement.json separately. Use it as the second argument to the current derive script. The first argument is the directory containing the current receipts. The expected exit is 1 and the JSON bytes are identical with Python optimization enabled.

```sh
python3 -B derive-oci-os.py . <predecessor-v06-supplement>
python3 -B -O derive-oci-os.py . <predecessor-v06-supplement>
sha256sum -c SHA256SUMS
```
