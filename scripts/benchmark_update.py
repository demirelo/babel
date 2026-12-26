"""Compare pybabel update in two source trees with CLDR data.

Run from the checkout under test, with a baseline checkout and two local inputs.
For example, run python scripts/benchmark_update.py ../base fr old.po new.pot
"""

import argparse
import subprocess
import sys
import tempfile
from pathlib import Path
from statistics import median
from time import perf_counter

# Isolate each process from installed packages and use the same Python for both trees.
ENTRY = """
import sys
sys.path.insert(0, sys.argv.pop(1))
sys.argv[0] = 'pybabel'
from babel.messages.frontend import main
sys.exit(main())
"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('baseline', type=Path)
    parser.add_argument('locale')
    parser.add_argument('po', type=Path)
    parser.add_argument('pot', type=Path)
    parser.add_argument('--pairs', type=int, default=4)
    args = parser.parse_args()
    trees = [args.baseline.resolve(), Path.cwd()]
    if trees[0] == trees[1] or args.pairs < 1:
        parser.error('Use two different checkouts and at least one pair.')

    original = args.po.read_bytes()
    reference = None
    times = {tree: [] for tree in trees}
    with tempfile.TemporaryDirectory() as directory:
        work = Path(directory)
        po = work / 'messages.po'
        (work / 'messages.pot').write_bytes(args.pot.read_bytes())
        python = [sys.executable, '-I', '-S', '-X', f'pycache_prefix={work / "cache"}']
        update = ['update', '-l', args.locale, '-i', 'messages.pot', '-o', po.name, '--previous']
        for tree in trees:
            if not (tree / 'babel/global.dat').is_file():
                parser.error(f'Run make import-cldr in {tree} first.')
            subprocess.run([*python, '-c', ENTRY, tree, '--version'], cwd=work, check=True)

        for pair in range(args.pairs):
            for tree in (trees if pair % 2 == 0 else trees[::-1]):
                po.write_bytes(original)
                command = [*python, '-B', '-c', ENTRY, tree, *update]
                start = perf_counter()
                subprocess.run(command, cwd=work, check=True)
                elapsed = perf_counter() - start
                times[tree].append(elapsed)
                print(f'{pair + 1}  {tree}  {elapsed:.4f} s', flush=True)
                output = po.read_bytes()
                if reference is None:
                    reference = output
                elif output != reference:
                    raise SystemExit(f'Output differs for {tree} in pair {pair + 1}')

    before, after = (median(times[tree]) for tree in trees)
    print(f'Medians {before:.4f} s -> {after:.4f} s ({before / after:.2f}x)')


if __name__ == '__main__':
    main()
