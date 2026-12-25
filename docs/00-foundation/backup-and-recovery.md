# Backup and recovery

The previous source folder was lost, so the rule is: **nothing exists until it is pushed and checked.**

## Routine

Commit small steps on a research branch, push, then compare the local and remote commit:

```bash
git push -u origin research/phase-0-2-foundation
```

```bash
git ls-remote origin refs/heads/research/phase-0-2-foundation
```

```bash
git rev-parse HEAD
```

The two identifiers must be equal.

## Second copy

GitHub is one location. Keep another, for example on a USB disk. A bundle is one file with the whole history:

```bash
git bundle create gsmr-research.bundle --all
```

```bash
git bundle verify gsmr-research.bundle
```

Store it outside the repository folder. Once a month is reasonable, and after each completed phase.

## Recovery

| Situation | Action |
|---|---|
| Local folder deleted | `git clone https://github.com/Shahar373/GSMR-Research.git`, then `git switch research/phase-0-2-foundation` |
| GitHub copy lost | `git clone gsmr-research.bundle GSMR-Research`, set a new remote, push |
| File deleted by mistake | `git restore --source=<commit> <path>` |
| Commit lost after a reset | `git reflog`, then `git branch rescue <commit>` |

After recovery run the checks in the [README](../../README.md#checks).

## What is not in the backup

Downloaded standards are excluded for copyright reasons. The catalogue keeps URL and SHA-256; `tools/fetch_standards.py` fetches them again. Publishers move files, so keep a private archive of the documents you rely on, outside Git.
