# Maintenance Guide — Midnight Glass GitHub Profile

## Overview
This profile README uses generated SVGs in `assets/` (built by `scripts/build_assets.py`) and live external stat services.

## Regenerating Assets
1. Update `data/projects.json` with verified repository metadata.
2. Run:
   ```bash
   python scripts/build_assets.py
   ```
3. Commit and push `assets/` and `README.md`.

## GitHub Actions Workflows
- `.github/workflows/snake.yml`: Generates `snake.svg` and `snake-dark.svg` on the `output` branch daily and on manual dispatch.
- `.github/workflows/assets.yml`: Re-runs `scripts/build_assets.py` weekly to refresh the embedded GitHub avatar.

## Provider Swap Guide
If an external image service returns 402/503 or rate-limits:
- **Stats & Top Languages**: Primary `github-readme-stats.vercel.app` (currently 503) → Fallback `github-readme-stats.shion.dev` (active).
- **Streak**: `streak-stats.demolab.com`.
- **Activity Graph / Trophies**: Currently omitted due to `vercel.app` 402 errors; re-add if self-hosted or restored.
- **Views**: `komarev.com/ghpvc` → Fallback `hits.sh`.

## Validation
Run `bash scripts/validate.sh` to verify all `assets/` paths exist and external URLs return HTTP 200.
