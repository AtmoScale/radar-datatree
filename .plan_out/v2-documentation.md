# Radar DataTree V2 documentation

Goal: a new user can start in minutes, and an expert can find every detail. The V1 site mixed both.

## Phase 1: new site for V2 (one PR)

Kept on its own branch until V2 is fully released: `main` publishes the site. The docs stay on GitHub
Pages: atmoscale.ai says what it is and why, the docs say how to use it, and each links to the other.

- [x] New structure: Get started, Guides, How it works, The paper, Reference, More
- [x] Every example reads the public V2 dataset and runs in the docs build
- [x] V1 to V2 page
- [x] Simpler home page and styles; one search box
- [x] `icechunk` 2.5 and `rustytree-xarray` 0.9 in `pyproject.toml`, `uv.lock`, `environment.yml` and the Colab cells
- [x] The paper has its own section, with methods, results, limits and references
- [x] Equations and sources (`concepts/measurements.md`), and figures from the real data on the main pages
- [x] README, changelog and CLAUDE.md
- [x] Existing page addresses unchanged
- [ ] Before the release: update the end date of V2 and "not live yet", then open the pull request

## Phase 2: move the notebooks to V2

Starts when V2 is live, because Notebook 1 is the entry from the AWS Open Data Registry.

- [ ] Notebook 1 opens V2 (same file name)
- [ ] Notebook 2 uses `views/` instead of `KLOT-lowsweeps`
- [ ] Notebooks 3 and 4 when KVNX exists in V2; compare the published numbers again
- [ ] Remove the V1 note from `docs/tutorials.md`

## Phase 3: when V2 replaces V1

- [ ] Update `reference/datasets.md` and `concepts/v1-to-v2.md` with the live date and the end of V1
- [ ] Update the AWS Open Data Registry entry
- [ ] Custom domain (#8), pages for institutions (#52)
