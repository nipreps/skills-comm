# Brain-mask QC script and output contract

The bundled scripts are the source of truth for implementation details. Run
image reads inside the retained analysis script. Submit it to Slurm when a
working scheduler is available; in a pod without Slurm, run it in the
foreground within pod limits and retain command, exit status, and logs.

## Scripts

- `scripts/qc_metrics.py` reads the anatomical image and binary mask, computes
  the numeric QC battery, and writes a JSON report. Inputs are positional:
  anatomical image, then mask. `--vol-range LO HI` overrides the adult T1w
  default of 900–1900 cm³.
- `scripts/afni_outline_qc.sh` checks that the caller loaded the pinned AFNI
  module, renders an outline in a job-specific temporary directory, validates
  PNG chunk CRCs and decompressed RGB dimensions, and publishes it without
  overwriting an existing file.
- `scripts/qc_mosaic.py` renders an optional filled-mask and contour mosaic.

Resolve the host `python3` path before loading AFNI. Check `numpy`, `nibabel`,
and `scipy` in that interpreter. The bundled `raster_png.py` uses only Python's
standard library for PNG encoding and PPM conversion, so Matplotlib and Pillow
are not needed. Export `HELPER_PYTHON` for the outline script; when called
directly it resolves `python3` and the adjacent skill directory itself. If a required
dependency is missing, report the limitation; do not install packages during
the QC run.

## Output set

For one run, save the metrics JSON, outline PNG, optional mosaic PNG, AI report,
and blank human verification form under the requested QC output directory. Set
the timestamp inside the run, save it with the Slurm job ID or pod run ID, and
reuse it in every filename. The metrics JSON records numeric values and verdict; it does
not claim visual review. Record dura and superior sagittal sinus inclusion as
UNVERIFIED unless the outline was actually inspected.
