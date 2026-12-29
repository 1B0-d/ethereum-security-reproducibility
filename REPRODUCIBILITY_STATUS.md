# Reproducibility status

Source: `mollesskin/combined_sdp`, main snapshot `a227d8b1cef21744c00c1fa406eecc15635502cc`. Downloaded into this workspace because the initial directory was empty. This derivative is prepared for the independent repository `1B0-d/ethereum-security-reproducibility`; original Git history and license notices are retained. Validation statements below describe the local checks, not successful remote CI or full experiment execution.

## Verified locally

* `python verify_results.py --json reproduction/published-verification.json`: PASS. Computed inventory 143, completed comparisons 38, four-arm comparisons 24, better 0, equal 22, worse 2.
* `python -m unittest discover -s tests -v`: three tests pass. Tests cover archived totals, changed DoS classifications changing totals, and missing inputs failing.
* `python -m py_compile run_all.py verify_results.py`: PASS.
* Access Control and Arithmetic lockfiles exist and resolve Hardhat 2.22.5. DoS's archived project contains a lockfile.

## Blocked / unverified

`python run_all.py --check` correctly exits with failure. Local tools are Python 3.11.9, Node.js 24.11.1 and npm 11.7.0, rather than requested 3.13.1 / 20.20.0 / 10.8.2. Hardhat dependencies, eth-tester, PyEVM and the native compiler toolchains are absent. Full experiment execution has not been validated. The check writes its detailed diagnosis to a fresh `reproduction/<timestamp>/run_manifest.json`.

Native compiler archives and several scripts are tied to the original macOS environment. Cross-platform binaries must be acquired and qualified before full reproduction; versions must not be silently substituted. The historical Python freezes are preserved as supplied and have not been installed successfully in a clean environment here.

Existing docs refer to an absent `experiments/final_evidence_v1/` directory. The verifier instead uses available family-level processed results. It is not an exhaustive validation of raw traces, all source hashes, preservation snapshots, or static analyzer results. The 38-case and 24-case totals do not establish independent samples or independent pattern components.

The supplied GitHub Actions workflow runs a clean published-evidence audit only. It has not been executed remotely in this session and does not validate the full experimental environment. A full experiment CI job or Docker environment remains future work after compiler portability and dependency installation are resolved.

## SimpleDAO dependency lock

An unconstrained lock generation with npm 10.8.2 failed with ERESOLVE: current hardhat-ethers 3.1.4 requires Hardhat ^2.28.0, conflicting with 2.22.5. Added a lock derived from the existing Access Control graph (hardhat-ethers 3.0.6 and chai-matchers 2.0.7), updated root metadata, then normalized with npm 10.8.2 offline. `npm ci --dry-run --ignore-scripts --offline --no-audit --no-fund` passes. This validates lock consistency only, not downloaded packages, lifecycle scripts or runtime execution.
