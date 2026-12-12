"""Verify the four-agent EFX proof and optionally regenerate the table."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

root = Path(__file__).resolve().parent
expected_table = 'db608688b695d9728e62593005afbc52257b0982dfa61adfc4051775a91e1e77'
reports = {'verify.py': 'verified.json', 'grid.py': 'grid.json',
           'stress.py': 'stress.json', 'controls.py': 'controls.json'}

def run(name):
    out = subprocess.check_output([sys.executable, '-B', str(root / name)], cwd=root)
    target = root / reports[name]
    if out != target.read_bytes():
        if json.loads(out) != json.loads(target.read_bytes()):
            raise RuntimeError('report differs from supplied result: ' + name)
        return name + ' OK (identical JSON content, different formatting)'
    return name + ' OK (byte-identical report)'

def regenerate():
    with tempfile.TemporaryDirectory(dir=root) as directory:
        binary = str(Path(directory) / 'search')
        subprocess.run([os.environ.get('CXX','c++'), '-std=c++17', '-O3',
                        str(root/'search.cpp'), '-o', binary], cwd=root, check=True)
        attempt = subprocess.run([binary], cwd=root, capture_output=True, check=True)
        if attempt.stdout != (root/'universal.txt').read_bytes():
            raise RuntimeError('regenerated certificate differs')
        if attempt.stderr != (root/'search.log').read_bytes():
            raise RuntimeError('regenerated search statistics differ')
    return 'search.cpp OK (byte-identical table and log)'

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--regenerate', action='store_true', help='compile and run the C++17 generator')
    parser.add_argument('--jobs', type=int, default=2, help='concurrent tests, use 1 for less memory')
    args = parser.parse_args()
    if not __debug__ or args.jobs < 1:
        parser.error('enable Python assertions and set --jobs to a positive integer')
    actual = sha256((root / 'universal.txt').read_bytes()).hexdigest()
    if expected_table != actual:
        raise RuntimeError('certificate digest differs from the paper')
    print('SHA-256', actual, flush=True)
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        tasks = [pool.submit(run, name) for name in reports]
        if args.regenerate:
            tasks.append(pool.submit(regenerate))
        for job in tasks:
            print(job.result(), flush=True)
    print('PASS')

if __name__ == '__main__':
    main()
