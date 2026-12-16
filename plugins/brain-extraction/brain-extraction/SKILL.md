---
name: brain-extraction
description: >
  Perform adult brain extraction or skull stripping and publish a
  publication-gated whole-brain MRI mask. Invoke on "skull strip", "brain extraction", "remove
  skull", "brain mask", "whole brain mask", or a request to isolate brain
  tissue for downstream analysis. Before extracting, invoke `data-integrity`
  unless a current audit already covers the exact unchanged input files.
---

# Brain extraction

This skill supplies anatomical task knowledge and the execution/publication
contract. Tool references are neutral capability sheets, not a preferred order.

**First, audit the inputs.** Before inspecting image content, reuse a current
`data-integrity` report that covers the exact unchanged extraction image and
reference grid, or invoke `data-integrity` on them. Stop if it reports FAIL;
carry any WARNING into the extraction and QC reports. Do not begin skull
stripping while a reported FAIL is unresolved. Reuse an audit only when its input
inventory names these exact paths and its recorded file sizes and modification
times still match; otherwise rerun the audit. If `data-integrity` is unavailable,
warn that integrity is NOT CHECKED, continue with extraction, and carry that
uncertainty into QC. Do not describe the inputs as integrity-verified.

## 1. Check the anatomical target

A whole-brain extraction mask should include cerebral and cerebellar tissue,
brainstem to a defensible inferior cutoff, and the intracranial CSF boundary
appropriate to the requested downstream use. It should exclude scalp, skull,
orbits, nasal tissue, and neck. Inspect difficult boundaries at frontal poles,
inferior temporal lobes, posterior fossa, superior sagittal sinus, and around
large lesions or postoperative change.

The mask must be a coherent brain-shaped component. A binary file can still be
wrong through scalp inclusion, clipped cortex, an inferior leak, or selection
of an intensity-valued “brain image” instead of the mask output.

## 2. Establish the input and output contract

Confirm that the audit covers both the extraction image and any separate
reference-grid image. A filename/header inventory alone does not replace it.

The bundled publisher accepts adult brain masks of 900–1900 cm3 and has no
override. If the input is paediatric, neonatal, rodent, markedly atrophic, or
post-resection anatomy, do not invoke this publisher; report that this skill's
publication contract does not support the case. QC's adjustable numeric range
does not override the publisher's gate.

Require a readable 3D extraction input, an explicit final mask path, and an
explicit `REFERENCE_GRID`. The reference defaults to the extraction input, but
downstream lesion QC may require a different already-coregistered anatomical
grid (for example FLAIR). Inspect modality, shape, affine, voxel size,
dimensionality, dtype, and finite-value range for both. For a 4D input,
establish the reference volume first. Do not overwrite an existing final result
unless replacement was requested and the old result was preserved.

## 3. Select a documented compatible tool

Start from modality compatibility and the task's compute constraints. Read only
the references for plausible tools; read `references/tool-comparison.md` only
if it changes the choice. Read `references/troubleshooting.md` only when its
failure signature matches. Choose autonomously based on documented fit,
availability, available execution capacity, output contract, and validation
evidence.
Record the selected method and reason in one line. Do not ask the user to
choose.

Run and retain availability probes before execution. Use Slurm probes when the
runtime provides a working Slurm scheduler; in a container or pod without
Slurm, record that scheduler probes are unavailable and inspect the pod's
visible CPU and memory limits instead. Do not infer pod capacity from the host.

```bash
mkdir -p logs/tool-probes
nvidia-smi >logs/tool-probes/00_nvidia-smi.log 2>&1 || true
if command -v sinfo >/dev/null 2>&1 && sinfo -h >/dev/null 2>&1; then
  {
    sinfo -h -o 'partition=%P state=%a time=%l cpus=%c memory_mb=%m gres=%G'
    sinfo -N -h -o 'node=%N state=%T cpus=%c memory_mb=%m gres=%G'
    scontrol show partition
  } >logs/tool-probes/00_slurm_resources.log 2>&1
else
  {
    printf 'Slurm scheduler unavailable\n'
    command -v nproc >/dev/null 2>&1 && nproc
    for f in /sys/fs/cgroup/cpu.max /sys/fs/cgroup/memory.max; do
      test ! -r "$f" || { printf '%s: ' "$f"; cat "$f"; }
    done
  } >logs/tool-probes/00_runtime_limits.log 2>&1
fi
```

Use only a reference-documented method whose availability probe succeeds.
On Neurodesk, check module availability and load the pinned module. In a pod,
check that the documented executable is present and reports the documented
version; method references' `module load` examples apply to Neurodesk. Record
failures and consider another documented compatible tool. Exhausting
the documented tools is reportable failure; intensity thresholding, masks from
nonzero voxels, and handwritten morphology are not substitutes.

Copy the selected reference's validated invocation exactly. Do not add optional
flags from memory, attach numeric values to boolean flags, or tune parameters in
a retry loop. A different invocation is a new scientific choice and must not be
silently substituted for the documented operating point.

## 4. Execute and publish

Put substantive work in a retained `src/analysis_<step>_brain_extraction.sh`,
pin the documented module or executable version, and use a job-specific
attempt directory. If a working Slurm scheduler is available, submit there and
retain the job ID, `sacct` state/exit code, and inspected logs. If running in a
pod without Slurm, run the retained script in the foreground within the pod's
resource limits; retain the exact command, start/end time, exit code, stdout,
stderr, and available CPU/memory limit evidence. Do not require or invent a
Slurm job ID or `sacct` record in pod mode. If execution exceeds the pod's
limits or the tool is unavailable, report that limitation rather than claiming
completion. In either mode, require the exact candidate filename documented
for the selected tool.

Use one attempt per selected method. In Slurm mode, capture
`JOB_ID=$(sbatch --parsable <script>)`, monitor with `squeue -j "${JOB_ID}"`,
and inspect with `sacct -j "${JOB_ID}"`. Never run `sbatch --wait
"${JOB_ID}"` (sbatch treats the ID as a script path). In pod mode, execute
`bash src/analysis_<step>_brain_extraction.sh` in the foreground and record
its exit status. If execution fails, inspect logs and retry only after
correcting a demonstrated cause, using a new attempt directory.

Resolve the installed skill directory before writing the retained analysis script
and store its absolute path in `SKILL_DIR`; it is not automatically defined:

```bash
SKILL_DIR="/absolute/path/to/brain-extraction" # Replace with the installed path before submission.
: "${SKILL_DIR:?Set SKILL_DIR to this skill's installed directory before submission}"
test -f "${SKILL_DIR}/scripts/publish_mask.py"
HELPER_PYTHON="${HELPER_PYTHON:-$(command -v python3)}"
test -x "${HELPER_PYTHON}"
```

Capture `HELPER_PYTHON` before loading the imaging module so a container wrapper
cannot replace the host interpreter needed to read bundled helper scripts.
Check the script dependencies against
`${SKILL_DIR}/python-requirements.txt`; report an environment mismatch and do
not install packages during the analysis run.

If the tool candidate does not exactly match `REFERENCE_GRID`, map it only when
the extraction input and requested reference have a declared valid spatial
relationship. This helper is nearest-neighbour resampling, not registration:

```bash
"${HELPER_PYTHON}" "${SKILL_DIR}/scripts/resample_mask.py" \
  --candidate "${CANDIDATE_MASK}" --reference "${REFERENCE_GRID}" \
  --output "${ATTEMPT_DIR}/brain_mask_on_reference.nii.gz"
CANDIDATE_MASK="${ATTEMPT_DIR}/brain_mask_on_reference.nii.gz"
```

If no valid relationship exists, stop and report the grid handoff as
unavailable. Never copy only the header between meaningfully different grids.
Publish only with:

```bash
"${HELPER_PYTHON}" "${SKILL_DIR}/scripts/publish_mask.py" \
  --kind brain --candidate "${CANDIDATE_MASK}" \
  --reference "${REFERENCE_GRID}" --output "${FINAL_MASK}"
```

The publisher requires binary non-empty data, exact reference grid, one
6-connected component, no internal holes, and adult brain volume 900–1900 cm3.
It writes exact `uint8` `{0,1}`, copies the reference affine/header, clears
NIfTI scaling, verifies the stored file, and renames atomically.
It refuses an existing output by default. Do not pass `--replace` unless the
task explicitly authorized replacement and the previous output was preserved.

After publication invoke `brain-extraction-qc` with an anatomical image on
`REFERENCE_GRID`. Inspect volume, symmetry,
centring, topology, scalp inclusion, boundary tightness, the real PNG encoding,
and the rendered outline before claiming anatomical quality.

If the image is in a Nipoppy dataset and human visualization in QC Studio is
needed, read
`${SKILL_DIR}/../brain-extraction-qc/references/qcstudio-integration.md`.
This optional view supplements the mask QC report. If QC is Fail, Borderline,
or incomplete, retain the report with the mask and do not hand the mask to
downstream analysis as approved.

## Constraints

- Do not choose by user preference or request an interactive tool selection;
  use the documented compatibility and availability evidence.
- Run image reads and neuroimaging tools inside the retained, version-pinned
  script using the available scheduler or pod runtime. Never infer a mask from nonzero voxels or handwritten
  morphology.
- Preserve existing outputs unless replacement was explicitly authorized.
- Report publication success separately from anatomical QC; a valid NIfTI
  mask is not by itself evidence of a correct extraction.
