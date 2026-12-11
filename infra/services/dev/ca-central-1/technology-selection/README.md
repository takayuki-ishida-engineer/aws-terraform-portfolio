# DEV technology-selection root (pre-implementation asset)

Resource-free root. Edit only the top of `technology-selection.auto.tfvars`; every
selectable value and its meaning is listed there. The root validates the
selection through `infra/modules/technology_selection` and outputs
`technology_selection_reference` for later consumption by other roots.

- No provider, no AWS credentials, no resources. Local backend (DEV rule).
- Selections never activate anything. Existing Closed Draft roots keep
  `configuration = null` and their gates.
- Not run: `terraform init/validate/plan` and CI were intentionally not executed
  for this asset (code-only pre-implementation task).

Effective values (DEV): see the module README table; every OR value is null in
the tfvars, so the Module Default (DEV environment default) applies.
