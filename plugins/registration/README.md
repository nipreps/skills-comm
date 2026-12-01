# registration

Perform and quality-control medical/neuroimaging image registration.

## Skills

- `registration/` — align, register, normalize, warp, resample, or spatially transform images using validated Neurodesk tools.
- `registration-qc/` — compute registration metrics and render visuals to return a structured PASS / BORDERLINE / FAIL verdict.

## Dependency

Both skills run the `data-integrity` skill before reading MRI inputs. Install or
make available the `neuroimaging-integrity` plugin as well. If it is unavailable,
the workflow stops and reports the missing dependency instead of bypassing the
input audit.

## Contributors

- original registration skill authors (names to be updated)
