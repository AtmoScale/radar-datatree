# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

radar-datatree is a public-facing repository that provides examples and tutorials for accessing Analysis-Ready Cloud-Optimized (ARCO) weather radar data using the Radar DataTree framework.

**Important Context**: This is the public companion to `raw2zarr` (a private repository). The conversion tool is private due to licensing discussions with UIUC OTM. This repository focuses on **reading and analyzing** already-converted data, not converting raw data.

## Implementation Workflow (per-phase)

Plans for non-trivial work live in `.plan_out/<kebab-case-name>.md` at the repo root, structured as numbered phases with checkboxes (see `.plan_out/qvp-benchmark-integration.md` as a format reference).

**For every phase in such a plan, follow this exact sequence — no shortcuts:**

1. **Implement** all refactor code for the phase end-to-end. Do not interleave phases.
2. **Smoke test** — run the smallest realistic check that the change works (notebook executes, import resolves, helper returns expected shape, etc.).
3. **Check** — the linters and the docs build pass (see *Common Commands*). See *Reviews* for the few changes that also get a review.
4. **Ask for explicit approval** before committing — never `git commit`/`push`/`gh pr create` autonomously.
5. **On approval**: commit, push, open the PR, then update the plan file by checking off the completed phase's items.
6. **Wait for the PR to merge** before starting the next phase. One PR per phase, not one mega-PR per plan.

## Architecture

The Radar DataTree framework uses:
- **xarray.DataTree**: Hierarchical data representation
- **Zarr v3**: Cloud-optimized storage format
- **Icechunk**: ACID-compliant transactional storage with version control
- **xradar**: Radar-specific I/O and analysis tools

Data is organized hierarchically by Volume Coverage Pattern (VCP) and sweep:
```
/VCP-34/sweep_0/  # Variables: DBZH, ZDR, RHOHV, PHIDP, VELOCITY
/VCP-34/sweep_1/
/VCP-12/sweep_0/
...
```

This is a documentation-focused repository. The actual library code under `src/radar_datatree/` is minimal — the primary content is the documentation site under `docs/` (Radar DataTree V2) and four self-contained Jupyter notebook tutorials (V1 datasets), built with Sphinx + MyST-NB.

## Documentation site

`docs/` has seven parts, in the toctrees of `docs/index.md`: *Get started* (installation, quickstart,
radar-basics), *Guides* (`guides/`, one question per page), *Machine learning*
(`guides/machine-learning.md`), *How it works* (`concepts/`), *The paper*
(`paper/` and notebooks 3 and 4), *Reference* (`reference/`) and *More* (tutorials, about).

- New readers come first: *Get started* and the guides use plain words and short examples; detail goes
  to `concepts/` and `reference/`.
- Pages with `file_format: mystnb` in the front matter run against the public V2 dataset in every
  uncached build. Keep each one under about 30 seconds and pin it to fixed past events.
- Say **dataset**, never *archive*, for what we publish (`nexrad-arco`). Published titles keep their words.
- **Stream, never copy.** Do not show readers how to save or download the data; one shared dataset plus a
  named version is what makes results repeatable (`guides/stream-and-share.md`).
- **Easy to follow, with full scientific rigor.** Equations, limits and references live in
  `concepts/measurements.md` and `paper/index.md`. Give a source for each scientific claim, and say which
  sizes or times a ratio compares.
- **Show it.** Prefer a figure from the real data to a paragraph. Diagrams are SVG in
  `docs/_static/diagrams/`; plot colors are `#0A7FB0`, `#D9661A`, `#7C5CBF`, in that order.
- **Plot radar maps with xarray**: `scan["DBZH"].plot(x="x", y="y", ...)`, not `ax.pcolormesh`. `x` and `y`
  stay in metres; a tick formatter writes them in km.
- For a time series of the lowest sweep, always send readers to the **views** (`concepts/virtual-references.md`,
  selected with `scan_time`), early and in every page where it fits.
- The paper section describes **V1** (KVNX). Keep it apart from the V2 pages, and do not change its numbers
  unless the paper changes.
- Do not promise that named versions (tags) are permanent until the maintainer confirms it.
- **AtmoScale brand**: every page has the dark bar of `docs/_templates/sections/announcement.html`, and the home page
  has *The technology* and a closing band. Keep promotion there, and out of the guides.
- The index at the left must stay visible down to 680px (`custom.css`, section 6).
- The docs say *how to use it*; atmoscale.ai says *what it is and why*. Link there, do not repeat it.
- Keep the addresses of existing pages (`quickstart`, `glossary`, `about`, …): the notebooks and other
  sites link to them.

## Available Data

V2 (what the docs use): `s3://nexrad-arco/v2/materialized/KLOT`, AWS `us-east-1`, anonymous. The user
pages about it are `docs/reference/` and `docs/concepts/`. V1 (what the notebooks use) is below.

NEXRAD KLOT data on OSN:
- Bucket: `nexrad-arco`
- Prefix: `KLOT-RT`
- Endpoint: `https://umn1.osn.mghpcc.org`
- Access: Anonymous
- AWS Open Data Registry: Submitted via [PR #3039](https://github.com/awslabs/open-data-registry/pull/3039)

## Common Commands

### Environment Setup

uv is the repo's tool: CI, Dependabot and `uv.lock` all use it. Use it for all work on the repo,
and run every command below through `uv run` (never bare `ruff`, `black`, `sphinx-build`,
`jupyter` or `pre-commit`) so it uses the locked environment.

```bash
# uv (recommended) — notebook stack plus the dev group (lint, docs build, pre-commit)
uv sync

# Conda (supported alternative for readers) — notebook stack only, no lint/docs tooling
conda env create -f environment.yml
conda activate radar-datatree
```

### Running Notebooks

```bash
uv run jupyter lab notebooks/
```

### Linting and Formatting

CI runs all three checks — they must all pass:

```bash
uv run ruff check .          # Linting (rules: E, W, F, I, B, UP; ignores E501; allows E402 in notebooks)
uv run ruff format .         # Ruff formatting
uv run black notebooks/      # Black formatting (notebooks directory)
uv run ruff check --fix .    # Auto-fix linting issues
```

Pre-commit hooks (`.pre-commit-config.yaml`, install once with `uv run pre-commit install`) run trailing-whitespace, end-of-file-fixer, check-yaml, check-added-large-files (max 1000KB), black, and ruff on commit.

### Building Documentation

```bash
uv run sphinx-build -b html docs _build/html
```

Sphinx uses `myst_nb` in `cache` execution mode with a 600-second per-cell timeout (`nb_execution_timeout` in `docs/conf.py`). Notebooks are re-executed only when code changes.

## Dependencies

All dependencies are now plain PyPI version ranges in `pyproject.toml` — the earlier custom
`xarray` fork and pinned `icechunk` commit are gone. Notable constraints:

- **numpy**: capped at `<2.6` deliberately; do not lift without re-running every notebook.
- **rustytree-xarray** `>=0.9.0`: the Rust DataTree backend the notebooks open with.
- **icechunk** `>=2.5.0,<2.6`: must match the icechunk minor rustytree-xarray is built against —
  a mismatch fails at runtime with `wrong msgpack marker` or `array had incorrect length`. Bump the
  two together, **and** in the Colab bootstrap `%pip install` cell of NB1–NB4 (Colab ignores
  `pyproject.toml`, so an unpinned `icechunk` there pulls the newest minor).
- **xarray**: the Colab cell also carries an explicit `xarray` floor — keep it in step with
  `pyproject.toml`. `environment.yml` may lag on xarray until conda-forge publishes the release.
- **environment.yml** (the conda alternative): neither CI nor Dependabot reads it, so it drifts
  unless kept by hand. **Any pin changed in `pyproject.toml` must be mirrored in
  `environment.yml` in the same PR** (and in the Colab cells, as above). A package conda-forge
  does not publish (`rustytree-xarray`) goes in its `pip:` block; if conda-forge has not yet
  published a version that satisfies a raised floor, keep the old floor with a comment saying why.
- **uv**: resolves from PyPI only. Do not re-add `scientific-python-nightly-wheels` as an extra
  index: with `unsafe-best-match`, `uv.lock` pinned `icechunk` to a nightly-index URL that the index
  later purged, and every `uv sync` 404'd until the lock was regenerated.

**Dependency updates are automated** by `.github/dependabot.yml`: weekly, batching minor/patch
Python bumps into one PR and raising majors individually, plus the GitHub Actions in the workflow.
There is no unit test suite, so every Dependabot PR is validated by the docs build re-executing all
notebooks (render-notebooks.yml triggers on `pyproject.toml`/`uv.lock`). A bump that breaks a
notebook fails CI and cannot merge. The `numpy` cap and the `icechunk`
minor pin are set by hand, so Dependabot ignores both packages entirely.

## Quick Start (Programmatic Access)

```python
import xarray as xr
import icechunk as ic

# Connect to KLOT data
storage = ic.s3_storage(
    bucket="nexrad-arco",
    prefix="KLOT-RT",
    endpoint_url="https://umn1.osn.mghpcc.org",
    anonymous=True,
    force_path_style=True,
    region="us-east-1",
)
repo = ic.Repository.open(storage)
session = repo.readonly_session("main")

# Open DataTree (lazy loading)
dtree = xr.open_datatree(
    session.store,
    zarr_format=3,
    consolidated=False,
    chunks={},
    engine="zarr",
)
```

## Key Files

- `notebooks/1.NEXRAD-KLOT-Demo.ipynb`: AWS Open Data access demo — **access only**: connect, open the tree, narrow with `group_filter`/`group`, select one scan, plot `DBZH`. Pinned to a fixed pre-2020 event (KLOT VCP-212, 2016-07-27 13:01 UTC) so it cannot age out of the live dataset. Deliberately does *not* plot the polarimetric quartet — that is NB2's job. **Filename is fixed**: this file is linked from the [AWS Open Data Registry page for nexrad-arco](https://registry.opendata.aws/nexrad-arco/). Never rename, move, or delete it; rewrites in place are fine.
- `notebooks/2.KLOT-LowSweeps.ipynb`: The `KLOT-lowsweeps` **virtual reference** dataset — opens it directly (no glob-and-concatenate), explains why `sweep_0`/`sweep_1` are a split cut at the same 0.48° elevation, and plots the polarimetric panel for the same 2016 storm as NB1
- `notebooks/3.QVP-Workflow-Comparison.ipynb`: Intermediate — QVP reproduction, ARCO vs file-based performance comparison
- `notebooks/4.QPE-Scaling-Benchmark.ipynb`: Advanced — Marshall–Palmer QPE accumulation, 1-day live + cluster-scaling templates (`notebooks/3.QPE-Snow-Storm.ipynb` is retired/build-excluded)
- `docs/conf.py`: Sphinx configuration (myst_nb, sphinx_book_theme)

## Notebooks are self-contained

There is **no shared helper module** — `notebooks/demo_functions.py` was deleted. Each notebook
carries the code it uses so it runs standalone on Colab or from a copy-paste, and there is no
invisible import for readers to chase.

Self-containment is not licence for long notebooks. When code is needed in more than one notebook,
duplicate it in its simplest correct form rather than reaching for a module:

- keep scientific math verbatim (QVP azimuthal averaging, Z–R, equivalence tolerances);
- replace formatted-print blocks with a small `pandas` table;
- drop parameters and branches no notebook exercises;
- tag long figure builders `hide-input` so the rendered page stays readable.

Recurring inline helpers, by notebook:
- `plot_polarimetric_panel(scan)` — 2×2 Z/ZDR/RHOHV/PHIDP snapshot (NB2 only; NB1 plots `DBZH`
  alone so the two notebooks don't duplicate the same figure)
- `concat_sweep(dtree, sweep)` — stitch one sweep across `VCP-*` nodes along `vcp_time`. No longer
  executed anywhere: NB2 now reads the pre-stitched `KLOT-lowsweeps` virtual dataset directly, and
  the only surviving copy is the non-executed cluster template in NB4. **Design rule if you
  reintroduce it: slice the time window *before* concatenating, never after.** Stitching the whole
  dataset sorts ~1M scans onto one axis and gets slower every day the radar runs; that cost is
  exactly what the virtual low-sweep dataset exists to remove. Use `join="exact"` so a mismatched
  azimuth/range grid raises instead of silently NaN-padding.
- `compute_qvp`, `list_nexrad_files`, `download_nexrad` (NB3)
- `rain_depth(z, a, b)` — Z–R depth; Marshall-Palmer rain a=200,b=1.6; Sekhon-Srivastava snow
  a=1780,b=2.21 (NB4)

## CI/CD

GitHub Actions workflow (`.github/workflows/render-notebooks.yml`):
- Triggers on push/PR to `main` when notebooks/, docs/, images/, assets/, `pyproject.toml`, `uv.lock`, or the workflow file change, plus a weekly scheduled cold-cache run
- Runs linting (ruff check, ruff format --check, black --check) before building
- Builds documentation with Sphinx (`uv run sphinx-build -b html docs _build/html`)
- Deploys to GitHub Pages (main branch only)
- Uses uv with Python 3.12 and caches .venv
- 25-minute job timeout

There is no formal test suite — notebook execution via Sphinx serves as integration testing.

### Branch Protection

The `main` branch has protection rules enabled:
- **Pull requests required** — no direct pushes to main
- **1 approving review** required before merging
- **Stale reviews dismissed** — re-review needed after new commits
- **Enforce admins** — rules apply to org owners too
- **Force pushes and branch deletion blocked**

All changes must go through a feature branch and PR workflow.

## Reviews

Most pull requests here get no separate code review: they are tutorials and documentation, and CI runs every notebook. One short review, once, before the merge, is for a change to the code that computes a number or a figure (rain depth, QVP, the timing comparison) or to the publishing workflow (`.github/workflows/`). Fix only real problems, in the same pull request: no style remarks, no second round, no follow-up issue. Then add a line to the description, for example `Reviewed once: no problems.`

## Reference Paper

Two distinct records — do not conflate them, and do not "correct" the preprint's title:

- **Journal article (submitted):** Ladino-Rincón et al. (2026). *Radar DataTree: A Cloud-Native
  AI-Ready Data Model for Accessible, Time-Aware Weather Radar Datasets.* Submitted to **IEEE
  Transactions on Big Data**. This is what the notebooks reproduce (NB3 Case Study I, NB4 Case
  Study II) and what "Cite this work" should point at.
- **Earlier preprint:** Ladino-Rincón & Nesbitt (2025). *Radar DataTree: A FAIR and Cloud-Native
  Framework for Scalable Weather Radar Archives.* arXiv:2510.24943 (28 Oct 2025). That really is
  the preprint's title on arXiv, so it stays verbatim wherever the preprint is cited.

## License

Apache License 2.0
