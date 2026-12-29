"""Learn the code templates the installer uses instead of NASM, or check them.

    python make_library.py learn  <bases> library.json --nasm ... --seed 0 --count 60
    python make_library.py check  <bases> library.json --nasm ... --seed 1 --count 60
    python make_library.py cover  <bases> library.json --seed 2 --count 800

learn: compose games with NASM and store new templates. check: the same games with and without NASM.
cover: compose games without NASM only, to find a template that is missing; --seed -1 takes every choice there is."""

import argparse
from concurrent.futures import ProcessPoolExecutor
import hashlib
from itertools import combinations
import json
from pathlib import Path
import random
import time

from assembler import HERE, Library, assemble
import compose


def sources():
    """What the assembly files say now. A template of an older file must not be used."""
    digest = hashlib.sha256()
    for file in sorted([*HERE.glob('*.asm'), *HERE.glob('*.inc')]):
        digest.update(file.name.encode() + b'\0' + file.read_bytes().replace(b'\r\n', b'\n') + b'\0')
    return digest.hexdigest()[:24]


def choices(seed, count):
    everything = set(compose.OPTIONS)
    if seed == 0:
        singles = [{o} for o in compose.OPTIONS] + [set(), everything]
        without = [everything - {o} | set() for o in compose.OPTIONS if o not in ('bows', 'classes')]
        without += [everything - {'classes', 'side-quests'}, everything - {'bows', 'classes', 'side-quests'}]
        return [(part, frozenset(compose.complete(o)), 'classic') for part in (1, 2) for o in singles + without]
    if seed == -1:
        every = {frozenset(compose.complete(c)) for n in range(len(everything) + 1) for c in combinations(compose.OPTIONS, n)}
        return [(part, options, 'classic') for part in (1, 2) for options in sorted(every, key=sorted)]
    r = random.Random(seed)
    return [(r.choice((1, 2)), frozenset(compose.complete(o for o in compose.OPTIONS if r.random() < r.choice((.3, .5, .8)))),
             r.choice(compose.THEMES)) for _ in range(count)]


def work(job):
    mode, bases, data, nasm, jobs = job
    library, problems, done = Library(data, nasm if mode == 'learn' else None), [], 0
    for part, options, theme in jobs:
        base = (bases / f'{compose.base_name(part, options, theme)}.EXE').read_bytes()
        name = f'{part} {theme} {" ".join(sorted(options))}'
        try:
            game = compose.compose(base, options, library)
            if mode == 'check' and compose.compose(base, options, nasm) != game:
                problems.append(f'different: {name}')
            done += 1
        except Exception as problem:
            problems.append(f'{type(problem).__name__} {problem}: {name}')
    return library.data, problems, done


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('mode', choices=('learn', 'check', 'cover'))
    parser.add_argument('bases', type=Path)
    parser.add_argument('library', type=Path)
    parser.add_argument('--nasm', type=str.split, default=['nasm'])
    parser.add_argument('--seed', type=int, default=0)
    parser.add_argument('--count', type=int, default=60)
    args = parser.parse_args()
    data = json.loads(args.library.read_bytes()) if args.library.is_file() else {'frozen': {}, 'templates': {}}
    if data.get('sources') != sources():
        if args.mode != 'learn':
            raise SystemExit('The assembly files have changed since this library was learned: run learn first')
        data = {'frozen': {}, 'templates': {}, 'sources': sources()}
    jobs = choices(args.seed, args.count)
    start, before = time.time(), len(data['templates'])
    with ProcessPoolExecutor(4) as pool:
        results = list(pool.map(work, [(args.mode, args.bases, data, args.nasm, jobs[n::4]) for n in range(4)]))
    if args.mode == 'learn':
        for found, _, _ in results:
            for piece, names in found['frozen'].items():
                data['frozen'][piece] = sorted({*data['frozen'].get(piece, ()), *names})
            data['templates'].update(found['templates'])
        args.library.write_text(json.dumps(data, sort_keys=True), encoding='ascii')
    problems = [p for r in results for p in r[1]]
    print(f'{args.mode}: {sum(r[2] for r in results)} games, {len(problems)} problems, templates {before} -> '
          f'{len(data["templates"])}, frozen {data["frozen"]}, {time.time() - start:.0f} s')
    for problem in problems[:8]:
        print(problem[:400])


if __name__ == '__main__':
    main()
