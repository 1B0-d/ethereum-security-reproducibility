# Reproducing the combined security design pattern study

This independent repository is based on [mollesskin/combined_sdp](https://github.com/mollesskin/combined_sdp), snapshot `a227d8b1cef21744c00c1fa406eecc15635502cc`. The original project and SmartBugs benchmark are credited to their respective authors. This derivative adds a reproducibility layer: orchestration, result verification, dependency records, documentation and an evidence-audit workflow. Original Git history and license notices are retained.

This project compares combined defenses with their individual components on existing Ethereum benchmark contracts. The reproducibility additions wrap the existing experimental code; they add no contracts, scenarios, or patterns. The upstream SmartBugs dataset documentation is retained below.

## Quick start

Audit the published case-level results using only Python's standard library:

```bash
python verify_results.py
python verify_results.py --json reproduction/published-verification.json
python -m unittest discover -s tests -v
```

Expected computed totals are 143 dataset source files, 38 completed comparisons, 24 four-arm comparisons, and 0 better / 22 equal / 2 worse combinations. Expected values are assertions, not the source of the computed values. `verify_results.py` counts source files and completed case records, groups scenario comparisons by original case, and compares V3 against both individual components. A gain over only one component is an equal result against the strongest component. Any regression takes precedence; superiority requires improvement over both. Repetitions, scenarios, single repairs and alternative workflows do not inflate the four-arm denominator.

Inputs are the three multifamily `file_summary.csv` and comparison tables, UC01's comparison JSON, UC02/UC03 and RE01–RE03 comparison CSVs, and SimpleDAO's two behavioral result JSONs. The latter's protection is recomputed from the payout, with repetition agreement checked. The JSON report lists the classification of every four-arm case. These are **processed-result consistency checks**, not proof that the raw experiments were freshly executed or that every frozen evidence hash was audited. Missing/malformed inputs or different totals produce a nonzero exit status.

After provisioning the toolchains below, run:

```bash
python run_all.py --check
python run_all.py
```

The runner executes Access Control, Arithmetic, Denial of Service, Reentrancy, and Unchecked Calls in that order. Each stage runs twice and invokes its existing analyzer. Reentrancy includes the existing SimpleDAO case; Unchecked Calls includes UC01 and UC02/UC03. It copies the repository into `reproduction/<UTC timestamp>/workspace/`, writes command logs and `run_manifest.json` alongside that workspace, and preserves the published files. A failed family is recorded and subsequent families are attempted; any failure causes a nonzero exit. A complete successful run verifies the newly generated tables inside its workspace. Partial runs do not claim to reproduce the global totals.

Run families separately with the same wrapper:

```bash
python run_all.py --only access_control
python run_all.py --only arithmetic
python run_all.py --only denial_of_service
python run_all.py --only reentrancy
python run_all.py --only unchecked_calls
```

`--output` accepts a new directory outside the repository or under `reproduction/`. Commands have a one-hour timeout each; raw errors remain in the logs. Existing output directories are rejected. Provision dependencies before copying; the runner does not silently install or upgrade tools.

## Toolchains and installation

| Tool | Target / recorded version |
| --- | --- |
| Node.js | 20.20.0 |
| npm | 10.8.2 |
| Python, behavioral environment | 3.13.1 |
| Hardhat | 2.22.5 |
| Slither | 0.11.6 |
| Mythril | 0.24.8 |
| Solidity | Per contract; `versions.csv`, scenario inputs and Hardhat configuration |

`.nvmrc`, `.python-version` and `toolchain-versions.json` record these pins. Use a version manager or the corresponding official installers, then verify `node --version`, `npm --version`, and `python --version`. If needed, install the exact npm release with `npm install --global npm@10.8.2` in the selected Node installation.

Create an isolated Python environment and install the exact behavioral dependency snapshot:

```bash
python -m venv .venv
# POSIX: source .venv/bin/activate
# Windows PowerShell: .venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

The requirements file references the complete recorded pip freeze rather than inventing new dependency resolutions. Availability and compatibility of those historical pins on a new platform still require qualification. A failed installation is a reproducibility failure, not permission to substitute versions. Slither and Mythril are separate static-analysis environments; their archived freezes are exposed through `requirements-slither.txt` and `requirements-mythril.txt`. Do not install all three into one environment or assume Mythril supports Python 3.13.1. Neither analyzer is needed for the five-family behavioral comparison audit above; the separate historical static pipeline is documented in `experiments/reentrancy/README.md`.

For Node projects, use **`npm ci`**, not an unconstrained install. Both Access Control and Arithmetic contain `project/package-lock.json`; their locks resolve Hardhat 2.22.5. Install in each directory:

```bash
cd experiments/multifamily_behavioral_v1/access_control_comparison_v1/project
npm ci
# Return to the repository root, then repeat in:
# experiments/multifamily_behavioral_v1/arithmetic_comparison_v1/project
```

The DoS `project/` and its lockfile are inside `experiments/multifamily_behavioral_v1/dos_comparison_v1/project.zip`. Extract its `project/` directory into that stage, then run `npm ci` there. The wrapper also extracts it if absent, but installation is still required before a successful run. SimpleDAO now has a `project/package-lock.json`, derived from the recorded Access Control dependency graph (same Hardhat 2.22.5/toolbox 5.0.0), with root metadata updated and normalized using npm 10.8.2 offline. `npm ci --dry-run --ignore-scripts --offline` succeeds; a real clean installation and execution are still unverified. Run `npm ci` in that project too. Fresh unconstrained resolution was tested and fails because current toolbox peer releases require newer Hardhat; the lock preserves the historical compatible graph. Confirm each installed Hardhat version with `node -p "require('hardhat/package.json').version"` from its project.

Restore native Solidity executables to the exact locations required by the existing Python runners:

* UC01: `experiments/reentrancy/toolchain/solc-0.4.19`.
* UC02/UC03: `experiments/multi_vulnerability/design_v1/toolchain/solc-0.4.18` and `solc-0.4.24`.
* RE01–RE03: `solc-0.4.10`, `solc-0.4.15`, `solc-0.4.19`, `solc-0.4.24` under either of the above toolchain directories.
* SimpleDAO: `experiments/multi_vulnerability/design_v1/toolchain/solc-0.4.2`.

The existing setup/download scripts and provenance records describe the original compiler acquisition. Some are macOS-specific. Use official platform-appropriate binaries, verify their published hashes and version output, and document platform qualification. Do not execute archived macOS binaries on Linux/Windows or silently change the compiler version. The compiler paths and hashes are logged by the existing runners. Native compiler availability, including old 0.4.x versions, is a prerequisite still requiring clean-system validation. Hardhat projects separately download the compiler versions declared in their configs and need network access on the first compile.

## Repository and evidence locations

| Path | Contents |
| --- | --- |
| `dataset/`, `versions.csv`, `vulnerabilities.json` | Original benchmark contracts, compiler mapping, annotations |
| `experiments/multifamily_behavioral_v1/` | Access Control, Arithmetic and DoS protocols, variants, Hardhat projects, raw runs and processed tables |
| `experiments/behavioral_pilot_v1/` | UC01 Python protocol and raw/derived results |
| `experiments/behavioral_transferability_v1/` | UC02/UC03 Python protocols and comparisons |
| `experiments/reentrancy_behavioral_v1/` | RE01–RE03 Python protocols and comparisons |
| `next_experiments/all_contracts_v1/simple_dao_v1/` | Existing additional SimpleDAO comparison |
| `docs/en/`, `evidence_update/` | Research narrative and indexed evidence; source-specific catalog |
| `reproduction/` | New isolated runs, logs, manifest and verification report; excluded from Git |

Raw results are in each experiment's `runs/<id>/raw/` or transaction JSONs next to `measurements.json`; derived results are `behavioral_results.csv`, `file_summary.csv`, `comparisons.csv`, or `comparison/`. DoS raw runs are published in `runs.zip`; the new runner generates fresh unpacked runs. Each stage's README, COMMANDS.md or reproduce.sh contains the original direct commands. Prefer the wrapper for fresh output paths.

## Validation status and known limitations

The local audit recomputed 143 / 38 / 24 / 0 / 22 / 2 from the downloaded repository snapshot `a227d8b1cef21744c00c1fa406eecc15635502cc`. The regression test changes DoS outcomes and confirms that the totals change, demonstrating that they are not printed constants. Missing inputs also fail verification.

A full clean-system experiment run has **not** been established. The current Windows environment has Python 3.11.9, Node 24.11.1 and npm 11.7.0, lacks installed Hardhat/PyEVM and native compilers, and fails `run_all.py --check`. `REPRODUCIBILITY_STATUS.md` records the check. The GitHub Actions workflow audits the published outputs and verifier on clean Ubuntu with Python 3.13.1; it does **not** claim to execute the five experimental families. Remote CI execution requires committing/pushing the workflow and inspecting its result.

Some existing documentation links `experiments/final_evidence_v1/`, which is absent from this snapshot. The new verifier uses the available family-level outputs instead. Some saved outputs contain absolute paths from the author's machine, and original preservation locks may include unavailable historical files. Such failures must be retained and repaired explicitly before claiming end-to-end reproduction. No experimental source or frozen protocol was changed in this reproducibility layer.

The 143-file inventory is not 143 completed protection tests. Single repairs and alternative workflows are outside the 24-case combination denominator. Historical arithmetic components may overlap and are not all independent defenses. Repetitions and clone families are not independent samples. These bounded local fixtures do not establish universal protection, production readiness, or superiority outside the tested scenarios.

---

# SB Curated: A Curated Dataset of Vulnerable Solidity Smart Contracts
SB Curated is a dataset for research in automated reasoning and testing of smart contracts written in Solidity, the primary language used in Ethereum. It was developed as part of the [execution framework SmartBugs](https://github.com/smartbugs/smartbugs), which allows the possibility to integrate tools easily, so that they can be automatically compared (and their results reproduced). To the best of our knowledge, SmartBugs Curated is the largest dataset of its kind.


## Vulnerabilities

SmartBugs Curated provides a collection of vulnerable Solidity smart contracts organized according to the [DASP taxonomy](https://dasp.co):

| Vulnerability | Description | Level |
| --- | --- | -- |
| [Reentrancy](https://github.com/smartbugs/smartbugs-curated/tree/main/dataset/reentrancy) | Reentrant function calls make a contract to behave in an unexpected way | Solidity |
| [Access Control](https://github.com/smartbugs/smartbugs-curated/tree/main/dataset/access_control) | Failure to use function modifiers or use of tx.origin | Solidity |
| [Arithmetic](https://github.com/smartbugs/smartbugs-curated/tree/main/dataset/arithmetic) | Integer over/underflows | Solidity |
| [Unchecked Low Level Calls](https://github.com/smartbugs/smartbugs-curated/tree/main/dataset/unchecked_low_level_calls) | call(), callcode(), delegatecall() or send() fails and it is not checked | Solidity |
| [Denial Of Service](https://github.com/smartbugs/smartbugs-curated/tree/main/dataset/denial_of_service) | The contract is overwhelmed with time-consuming computations | Solidity |
| [Bad Randomness](https://github.com/smartbugs/smartbugs-curated/tree/main/dataset/bad_randomness) | Malicious miner biases the outcome | Blockchain |
| [Front Running](https://github.com/smartbugs/smartbugs-curated/tree/main/dataset/front_running) | Two dependent transactions that invoke the same contract are included in one block | Blockchain |
| [Time Manipulation](https://github.com/smartbugs/smartbugs-curated/tree/main/dataset/time_manipulation) | The timestamp of the block is manipulated by the miner | Blockchain |
| [Short Addresses](https://github.com/smartbugs/smartbugs-curated/tree/main/dataset/short_addresses) | EVM itself accepts incorrectly padded arguments | EVM |

## Example
Contracts are annotated with a comment containing information about their source (`@source`), author (`@author`), and line numbers of where vulnerabilities are reported (`@vulnerable_at_lines`). For each identified line, a comment with the type of the vulnerability is added (`// <yes> <report> CATEGORY`).
Here is the example of `time_manipulation/timed_crowdsale.sol`, which identifies a vulnerability of type `TIME_MANIPULATION` in line 19:

```
/*
 * @source: https://github.com/SmartContractSecurity/SWC-registry/blob/master/test_cases/timestamp_dependence/timed_crowdsale.sol
 * @author: -
 * @vulnerable_at_lines: 13
 */

pragma solidity ^0.4.25;

contract TimedCrowdsale {
  // Sale should finish exactly at January 1, 2019
  function isSaleFinished() view public returns (bool) {
    // <yes> <report> TIME_MANIPULATION
    return block.timestamp >= 1546300800;
  }
}
```

## Adding New Contracts
We welcome the community to add new contracts or update existing annotations. Please create a new pull request with the new information, following the annotation style described above. Moreover, please update the `vulnerabilities.json` file at the root of the repository. You can update this file by running the script `scripts/get_vulns_lines.js`. We suggest that you format the JSON file by running `python -m json.tool`.


## Work that uses SmartBugs Curated
- [A previous version of SmartBugs Curated was used to compare 9 analysis tools](https://joaoff.com/publication/2020/icse) (work published at ICSE 2020). The contracts used in this study are listed in the [file ICSE2020_curated_69.txt](https://github.com/smartbugs/smartbugs-curated/blob/main/ICSE2020_curated_69.txt). The results are available in a [separate repository](https://github.com/smartbugs/smartbugs-results).
- [SmartBugs Curated was used to evaluate a simple extension of Smartcheck](https://joaoff.com/publication/2020/ase) (work published at ASE 2020, _Tool Demo Track_)
- **... you are more than welcome to add your own work here!**

## License
All the contracts were obtained from public websites or using [Etherscan](http://etherscan.io) and they retain their original licenses. For all the other files, the [license detailed in the file LICENSE](LICENSE) applies.
