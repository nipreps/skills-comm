# Brain-lesion workflows

Autonomous routing and reproducible segmentation/QC for common brain-lesion tasks. The skills use MRI evidence and explicit uncertainty; they do not make clinical diagnoses.

## Skills

| Skill | Slash command | Use |
|---|---|---|
| `skills/lesion-identification/` | `/lesion-identification` | Characterize an unspecified or ambiguous lesion and report evidence and uncertainty. |
| `skills/lesion-segmentation/` | `/lesion-segmentation` | Route generic segmentation requests to identification and, when evidence meets its eligibility rule, a supported pathology-specific workflow. |
| `skills/acute-stroke-segmentation/` | `/acute-stroke-segmentation` | Segment an established acute ischaemic lesion from diffusion MRI. |
| `skills/chronic-stroke-segmentation/` | `/chronic-stroke-segmentation` | Segment an established chronic infarct or encephalomalacic cavity from structural MRI. |
| `skills/wmh-segmentation/` | `/wmh-segmentation` | Segment established white-matter hyperintensities from structural MRI. |
| `skills/lesion-segmentation-qc/` | `/lesion-segmentation-qc` | Assess lesion masks with numeric checks, visual overlays, and a human verification form. |

The workflows target Neurodesk with version-pinned modules and SLURM. Detailed tool invocations, QC criteria, and output contracts live in each skill's `references/` directory.

## Install

```bash
# Session-only testing
claude --plugin-dir ./plugins/brain-lesion

# Permanent install
claude plugin install ./plugins/brain-lesion
```

## Optional integrity audit and producer dependencies

Installing or making available the `neuroimaging-integrity` plugin is
recommended for the `data-integrity` handoff. If it is unavailable, warn that
integrity is NOT CHECKED and carry that uncertainty forward. Brain-mask
generation and brain-mask QC still require the existing `brain-extraction`
collection. Other unavailable producer dependencies stop safely; skills do not
ask for a tool choice or manufacture a replacement workflow.

Skills with bundled Python helpers carry a local `python-requirements.txt`, so
an individually installed helper skill retains its dependencies. The
plugin-level file pins the combined plugin environment. Do not install packages
during a Slurm job or active analysis run.

## Contributors

- micmas
