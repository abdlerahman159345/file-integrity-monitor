# File Integrity Monitor

A small Python tool that takes a snapshot of a folder (a sha256 hash of every
file in it) and later tells you exactly what changed, what appeared and what
disappeared. I wrote it while studying cybersecurity, file integrity checking
is how tools like Tripwire catch attackers who edit files on a server, and I
wanted to understand the idea by building a tiny version myself.

No dependencies, standard library only, works on Linux, mac and Windows.

## How it works

`init` walks the folder, hashes every file and saves the result in a
`baseline.json` inside that folder. `check` hashes everything again and
compares. If a single byte of a file changes, the hash is completely
different, so nothing slips through.

```
python3 fim.py init myfolder
python3 fim.py check myfolder
```

Example output after someone edits a file and drops a new one:

```
baseline from 2026-11-27 21:05:14 (3 files)

CHANGED  app.conf
ADDED    backdoor.sh

1 changed, 1 added, 0 removed
```

`check` exits with code 1 when something changed, so you can wire it into a
cron job or a script and get woken up only when it matters. `.git`,
`__pycache__` and friends are skipped on purpose.

## Commands

- `init <folder>` save a baseline
- `check <folder>` compare against the baseline
- `check <folder> --update` accept the current state as the new baseline
- `reset <folder>` delete the baseline

## Tests

```
python3 -m unittest test_fim
```
