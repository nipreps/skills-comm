# registration

Perform and quality-control medical/neuroimaging image registration.

## Skills

- `registration/` — align, register, normalize, warp, resample, or spatially transform images using validated Neurodesk tools.
- `registration-qc/` — compute registration metrics and render visuals to return a structured PASS / BORDERLINE / FAIL verdict.

## Input integrity

Both skills run the `data-integrity` skill before reading MRI inputs when it is
available. Installing `neuroimaging-integrity` is recommended. If unavailable,
warn that integrity is NOT CHECKED and continue without claiming an audit passed.

## Contributors

- original registration skill authors (names to be updated)
