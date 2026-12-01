# fc-matrix-generation

Generate functional connectivity matrices from resting-state fMRI.

## Skills

- `fc-matrix-generation/` — extract ROI time series, compute correlation matrices, and save edge vectors ready for harmonization.

## Dependency

This skill runs `data-integrity` before reading fMRI inputs. Install or make
available the `neuroimaging-integrity` plugin as well. If it is unavailable,
the workflow stops and reports the missing dependency instead of bypassing the
input audit.

## Contributors

- Alisha Kodibagkar
