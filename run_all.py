"""Run existing protocols in an isolated copy; preserve published evidence."""
import argparse
import datetime
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import zipfile

ROOT = Path(__file__).resolve().parent
MULTI = 'experiments/multifamily_behavioral_v1/'
STAGES = {'access_control': MULTI + 'access_control_comparison_v1',
          'arithmetic': MULTI + 'arithmetic_comparison_v1',
          'denial_of_service': MULTI + 'dos_comparison_v1'}
FAMILIES = [*STAGES, 'reentrancy', 'unchecked_calls']


def execute(cmd, cwd, log, env=None):
    with log.open('w', encoding='utf-8') as stream:
        stream.write(json.dumps({'command': list(map(str, cmd)), 'cwd': str(cwd)}) + '\n')
        stream.flush()
        subprocess.run(list(map(str, cmd)), cwd=cwd, env=env, stdout=stream,
                       stderr=subprocess.STDOUT, check=True, timeout=3600)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--only', choices=FAMILIES, nargs='+', default=FAMILIES)
    parser.add_argument('--check', action='store_true', help='Check prerequisites without executing protocols')
    parser.add_argument('--output', type=Path, help='New, nonexistent output directory')
    args = parser.parse_args()
    stamp = datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    output = (args.output or ROOT / 'reproduction' / stamp).resolve()
    if output.is_relative_to(ROOT) and not output.is_relative_to(ROOT / 'reproduction'):
        parser.error('Output inside the repository must be under reproduction/ (avoids recursive copying)')
    output.mkdir(parents=True, exist_ok=False)
    report = {'started_utc': stamp, 'python': sys.version, 'check_only': args.check, 'families': {}}
    workspace = output / 'workspace'
    # Dependencies are copied too when provisioned; no original result is overwritten.
    if not args.check:
        shutil.copytree(ROOT, workspace, ignore=shutil.ignore_patterns('.git', 'reproduction', '__pycache__', '.venv', 'venv'))
    root = ROOT if args.check else workspace
    npm = shutil.which('npm.cmd' if os.name == 'nt' else 'npm')
    node = shutil.which('node')

    def cmd(command, cwd, name, env=None):
        execute(command, cwd, output / (name + '.log'), env)

    def hardhat(stage, name):
        project = stage / 'project'
        cli = project / 'node_modules/hardhat/internal/cli/cli.js'
        if not node or not cli.is_file():
            raise RuntimeError(f'Missing Node/Hardhat: run npm ci in {project}')
        version = json.loads((project / 'node_modules/hardhat/package.json').read_text())['version']
        if version != '2.22.5':
            raise RuntimeError(f'Expected Hardhat 2.22.5; actual {version}')
        paths = []
        for i in (1, 2):
            dest = stage / 'runs' / f'reproduction_{stamp}_{i}'
            env = dict(os.environ, OUTPUT_DIR=str(dest))
            cmd([node, cli, 'clean'], project, f'{name}_{i}_clean')
            cmd([node, cli, 'compile'], project, f'{name}_{i}_compile')
            cmd([node, cli, 'run', '--no-compile', 'measure.js'], project, f'{name}_{i}_run', env)
            paths.append(dest)
        analyzer = 'validate.py' if name == 'denial_of_service' else 'analyze.py'
        cmd([sys.executable, stage / analyzer, '--run1', paths[0], '--run2', paths[1], '--output', stage], root, name + '_analysis')

    def python_stage(folder, runner, name):
        stage = root / 'experiments' / folder
        paths = [stage / 'runs' / f'reproduction_{stamp}_{i}' for i in (1, 2)]
        for i, dest in enumerate(paths, 1):
            cmd([sys.executable, stage / 'tests' / runner, '--output', dest, '--repetition', str(i)], root, f'{name}_{i}')
        cmd([sys.executable, stage / 'tests/summarize.py', *paths, '--comparison-output', stage / 'comparison'], root, name + '_analysis')

    for family in args.only:
        print(f'Running {family}...', flush=True)
        try:
            if not args.check:
                for executable, expected in [(sys.executable, 'Python 3.13.1'), (node, 'v20.20.0'), (npm, '10.8.2')]:
                    actual = subprocess.check_output([executable, '--version'], text=True).strip() if executable else 'missing'
                    if actual != expected:
                        raise RuntimeError(f'Expected {expected}; actual {actual}. See README.')
            if args.check:
                problems = []
                if sys.version_info[:3] != (3, 13, 1):
                    problems.append('requested Python 3.13.1; actual ' + sys.version.split()[0])
                for executable, expected in [(node, 'v20.20.0'), (npm, '10.8.2')]:
                    actual = subprocess.check_output([executable, '--version'], text=True).strip() if executable else 'missing'
                    if actual != expected:
                        problems.append(f'expected {expected}; actual {actual}')
                if family in STAGES:
                    project = root / STAGES[family] / 'project'
                    if not (project / 'node_modules/hardhat/package.json').is_file():
                        problems.append(f'Hardhat not installed in {project}')
                else:
                    for module in ('web3', 'eth_tester', 'eth'):
                        import importlib.util
                        if importlib.util.find_spec(module) is None:
                            problems.append('missing Python module ' + module)
                    versions = ('0.4.10', '0.4.15', '0.4.19', '0.4.24', '0.4.2') if family == 'reentrancy' else ('0.4.18', '0.4.19', '0.4.24')
                    for version in versions:
                        locations = [root / 'experiments' / p / ('solc-' + version) for p in ('reentrancy/toolchain', 'multi_vulnerability/design_v1/toolchain')]
                        if not any(p.is_file() for p in locations):
                            problems.append('native solc-' + version + ' missing')
                if problems:
                    raise RuntimeError('; '.join(problems))
            elif family in STAGES:
                stage = root / STAGES[family]
                if not (stage / 'project').exists() and (stage / 'project.zip').exists():
                    with zipfile.ZipFile(stage / 'project.zip') as archive:
                        for member in archive.infolist():
                            target = (stage / member.filename).resolve()
                            if not target.is_relative_to(stage.resolve()):
                                raise RuntimeError('Unsafe archive member')
                            if member.filename.startswith('project/'):
                                archive.extract(member, stage)
                hardhat(stage, family)
            elif family == 'reentrancy':
                python_stage('reentrancy_behavioral_v1', 'run_reentrancy.py', family)
                stage = root / 'next_experiments/all_contracts_v1/simple_dao_v1'
                cmd([sys.executable, stage / 'prepare.py'], root, 'simple_dao_prepare')
                cli = stage / 'project/node_modules/hardhat/internal/cli/cli.js'
                for i in (1, 2):
                    cmd([node, cli, 'run', '--no-compile', 'scripts/run.js'], stage / 'project', f'simple_dao_{i}', dict(os.environ, SIMPLE_DAO_RUN_ID=f'r{i}'))
            else:
                python_stage('behavioral_pilot_v1', 'run_pilot.py', 'unchecked_pilot')
                python_stage('behavioral_transferability_v1', 'run_transfer.py', 'unchecked_transfer')
            report['families'][family] = {'status': 'prerequisites_checked' if args.check else 'completed'}
        except (OSError, RuntimeError, subprocess.SubprocessError) as exc:
            report['families'][family] = {'status': 'failed', 'error': str(exc)}
            print(f'FAIL {family}: {exc}', flush=True)
    failed = any(x['status'] == 'failed' for x in report['families'].values())
    if not args.check and not failed and set(args.only) == set(FAMILIES):
        try:
            cmd([sys.executable, root / 'verify_results.py', '--json', output / 'verification.json'], root, 'verify_results')
        except (OSError, subprocess.SubprocessError) as exc:
            report['verification_error'] = str(exc)
            failed = True
    report['success'] = not failed
    (output / 'run_manifest.json').write_text(json.dumps(report, indent=2) + '\n')
    print(f'Manifest: {output / "run_manifest.json"}')
    return int(failed)


if __name__ == '__main__':
    raise SystemExit(main())
