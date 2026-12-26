# Release contracts

These contracts compare committed files with each other. They run offline, need no AWS access and prove no real operation. Every file below is in `cicd/contracts/` and has a test next to it.

## What each contract compares

| Contract | Compares | Refuses |
| --- | --- | --- |
| `profile_rules.py` | The eight profiles of `infra/catalog/profiles/contracts.json`, 17 rules, root modes and `infra/catalog/account-limits.json` | A forbidden combination, a missing producer, an existing root without an approved design. An unknown fact stays OPEN |
| `encryption.py` | `infra/catalog/encryption.json` with every resource that stores data, and with a saved plan | A stored data type without a row or key setting, a plan with a weaker setting or an implicit replacement |
| `address_budget.py` | `infra/catalog/address-budget.json` with the network root, the modules and the Karpenter limits | More addresses than the planned peak, a consumer without a share |
| `reuse.py` | Fixed Regions, dummy accounts and project names in shared code | A fixed value without a reason in `infra/catalog/reuse.json` |
| `test_account_owners.py` | Settings that exist once per account or Region | A second root that writes the same setting |
| `supply_inventory.py` | `kubernetes/addon-charts.lock.json`, the pin record, images and the programs of the workflow candidates | A chart without its archive, a program that is neither pinned nor named |
| `image_generations.py` | `kubernetes/image-generations.json` with both image locks, the pin record and the mirror policy | Another digest than the lock, an approval without a committed index, an allowed source, the recorded publisher key or a publisher signature, and a skipped transparency log without an Owner decision |
| `artifacts.py`, `provenance.py` | Built functions, packages and their attestations | A handler that is not in the archive, another commit, tree or builder |
| `signatures.py` | The signed document of an image signature, with a key made for the test | Another key, digest, repository or signer, and a synthetic signer for a release |
| `release_exceptions.py` | `cicd/release-exceptions.json` | An exception without a digest or a decision, longer than 30 days (HIGH) or 90 days (MEDIUM), and any exception for a CRITICAL or known exploited finding |
| `packer_offline.py` | One Packer call | Every call except the syntax check of a committed template with synthetic values |
| `history_scan.py` | What the refs of an approved local clone reach: branches, tags, pull request heads | It reports its scope, every gap, and the place and kind of a finding, never the value. A gap is never clean |
| `change_class.py` | Changed paths | It names the class of a change. A class never lowers the CI mode |
| `root_plan.py` | Order, backend, State key and allowed operation of every root, from both catalogs | An unknown root, a table of the operator scripts that differs |

`scripts/ci/ci_record.py` prints two records at the end of a PR Safety run. The first says what GitHub knows about the run, the second what a run in FULL mode proved. A run in IMPACT mode gives no Full CI evidence.

## Images

- `kubernetes/images.lock.json` holds the three runtime images. It never changes for an add-on.
- `kubernetes/addon-images.lock.json` holds the add-on images. An entry has no repository and is never rendered until `kubernetes/image-generations.json` approves it.
- The three legacy repositories keep AES-256. New repositories come from `new_repositories` in the registry root and use the data key.
- A generation that stays for a rollback stands under `previous`. Signature and SBOM objects stand under `referrers`.

## Charts

No add-on chart archive is in the repository yet, so every add-on chart is refused. To approve one:

1. Take the archive from the source in the lock and compare its SHA-256 with the recorded one.
2. Put it into `kubernetes/vendor/` and set `archive` and `crds_sha256`. `python3 cicd/contracts/supply_inventory.py` shows what differs.
3. Render it offline with the committed values, compare the images with the image lock and record the digest of the result.
4. Change the status of the lock only when no chart is left without an archive.

## Addresses

Each PROD root takes a share of the private, database or warehouse subnets. The network root owns the plan. A root checks its own sizes against its share when `address_plan` is set. Set `pod_addressing = { warm_ip_target = 2, minimum_ip_target = 10 }` in the platform root first, because the budget counts eleven addresses per node. The table is a plan: read the free addresses of the subnets before every change that adds an address.

## Before a plan is approved

- `scripts/local-workflow/run.py` refuses a saved plan that removes a customer managed key or replaces stored data.
- A role that writes logs for a data service needs the log group in its `log_group_names` input. The groups are named after the service, for example `/aws/msk/<project>-prod-...`.
- A release exception ends with its date or with the next base image, whichever comes first.
