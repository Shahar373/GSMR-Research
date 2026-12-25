# GSMR Analyzer: source

A desktop application with four modes: LIVE RF (no driver in this version), LAB LIVE, REPLAY and SIMULATION. The overview is in [docs/desktop](../../docs/desktop/README.md).

## Run from source

Python 3.12 or later, 64-bit.

```bash
python -m pip install -r apps/desktop/requirements/dev.txt
```

```bash
cd apps/desktop && python -m gsmr_analyzer
```

Options: `--lang en|he`, `--data-dir FOLDER`, `--self-test FOLDER`, `--lab-producer SECONDS`, `--version`.

## Test and measure

```bash
python -m pytest -q apps/desktop/tests
```

```bash
python apps/desktop/tools/benchmark.py
```

`python -m pytest -q` in the root of the repository also runs the engine and database tests. The interface tests are left out where Qt is not installed, and the header of the test run says so.

## Build the Windows packages

On 64-bit Windows, with [Inno Setup 6](https://jrsoftware.org/isinfo.php):

```bash
python -m pip install -r apps/desktop/requirements/build.txt
```

```bash
python apps/desktop/packaging/build.py
```

The ZIP file, the installer and `SHA256SUMS.txt` are written to `apps/desktop/dist`. They must not be committed. The workflow [desktop-windows.yml](../../.github/workflows/desktop-windows.yml) does the same on GitHub, and then installs and starts the packages on fresh machines.

Package versions are fixed and time stamps come from the commit. Two builds of one commit have the same content, but they were not compared bit for bit.

## Rules

- No radio driver, network, import or process code. Tests check the imports and that the list of radio devices is empty.
- A new source implements `DataSource`, declares its origin and never stands in for another source.
- Every text exists in English and Hebrew. A test compares the keys and placeholders.
- After a change to `standards/requirements.json` or the open questions, run `python apps/desktop/tools/sync_references.py`.
- Never change a released entry of `MIGRATIONS`; add a new one.
