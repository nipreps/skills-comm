# fc-matrix-generation

Generate functional connectivity matrices from resting-state fMRI.

## Skills

- `fc-matrix-generation/` — extract ROI time series, compute correlation matrices, and save edge vectors ready for harmonization.

## Input integrity

This skill runs `data-integrity` before reading fMRI inputs when it is
available. Installing `neuroimaging-integrity` is recommended. If unavailable,
warn that integrity is NOT CHECKED and continue without claiming an audit passed.

## Contributors

- Alisha Kodibagkar
