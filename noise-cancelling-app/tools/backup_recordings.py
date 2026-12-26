#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = ["huggingface_hub>=1.0"]
# ///
"""Back up the recordings to a private Hugging Face dataset, index them, and fetch them back.

    uv run tools/backup_recordings.py plan             # hash and index, upload nothing
    uv run tools/backup_recordings.py backup           # upload new files, verify, update the index
    uv run tools/backup_recordings.py list [TEXT]      # show indexed runs containing TEXT
    uv run tools/backup_recordings.py fetch RUN        # download one run into fetched-recordings/

The GitHub repo is public, so the index lives only in the private dataset.

It only ever adds or updates files in the dataset. Nothing local is moved or deleted,
and index rows stay after a local file is gone.
"""
import argparse
import csv
import hashlib
import io
import json
import re
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

REPO_ID = "lurifaxel/soundgen-recordings"
MAIN_RUNS = "noise-cancelling-app/runs"
EXTRA_RUNS = ".claude/worktrees/*/noise-cancelling-app/runs"
NOTES = "noise-cancelling-app/docs/experiments"
# Camera output can show a face, so it is never uploaded by default.
CAMERA_TYPES = {".mp4", ".mov", ".avi", ".mkv", ".webm", ".jpg", ".jpeg", ".png", ".heic", ".webp"}
STILL_RECORDING_SECONDS = 600
RUN_FOLDER = re.compile(r"^\d{8}-\d{6}([-_].*)?$")
RUN_FIELDS = ["run", "date", "status", "room", "noise_source", "settings", "experiment_note", "files", "bytes",
              "checksum"]
FILE_FIELDS = ["path", "stored_as", "bytes", "sha256", "git_sha1"]


def repo_root():
    """The main checkout, also when this file is in a worktree."""
    common = subprocess.check_output(
        ["git", "-C", str(Path(__file__).parent), "rev-parse", "--path-format=absolute", "--git-common-dir"], text=True)
    return Path(common.strip()).parent


def hashes(path):
    size = path.stat().st_size
    sha256, sha1 = hashlib.sha256(), hashlib.sha1(b"blob %d\0" % size)
    with path.open("rb") as handle:
        while chunk := handle.read(1 << 20):
            sha256.update(chunk)
            sha1.update(chunk)
    return {"bytes": size, "sha256": sha256.hexdigest(), "git_sha1": sha1.hexdigest()}


def run_of(relative):
    """The dated run folder holding a file, or else the file's folder."""
    parts = Path(relative).parts[:-1]
    for i, part in enumerate(parts):
        if RUN_FOLDER.match(part):
            return "/".join(parts[: i + 1])
    return "/".join(parts)


def run_folders(root):
    """[(name in the dataset, folder)] for the main checkout and every worktree, wherever it is."""
    listed = subprocess.check_output(["git", "-C", str(root), "worktree", "list", "--porcelain"], text=True)
    inside = [root / MAIN_RUNS, *sorted(root.glob(EXTRA_RUNS))]
    found = [(folder.relative_to(root).as_posix(), folder) for folder in inside]
    for line in listed.splitlines():
        folder = Path(line.removeprefix("worktree ")) / MAIN_RUNS
        if line.startswith("worktree ") and folder.is_dir() and not folder.is_relative_to(root):
            found.append((f"{folder.parents[1].name}/{MAIN_RUNS}", folder))
    return found


def scan(root):
    """Return {path: hashes} for every recording, plus what was left out and why."""
    found, camera, busy = {}, [], []
    now = time.time()
    for name, folder in run_folders(root):
        for path in sorted(folder.rglob("*")):
            if path.is_symlink() or not path.is_file() or path.name == ".DS_Store":
                continue
            relative = f"{name}/{path.relative_to(folder).as_posix()}"
            if path.suffix.lower() in CAMERA_TYPES:
                camera.append(relative)
                continue
            if now - path.stat().st_mtime < STILL_RECORDING_SECONDS:
                busy.append(relative)
            else:
                found[relative] = path
    files = {p: {**hashes(f), "source": str(f)} for p, f in found.items()}
    # Upload each distinct content once; the main folder wins over worktree copies.
    stored = {}
    for path in sorted(files, key=lambda p: (not p.startswith(MAIN_RUNS), p)):
        files[path]["stored_as"] = stored.setdefault(files[path]["sha256"], path)
    return files, camera, busy


def read_json(path):
    try:
        data = json.loads(path.read_text())
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def compact(values):
    return "; ".join(f"{k}={v}" for k, v in values.items()) or "unknown"


def describe(folder):
    """Room, noise source and settings exactly as the run saved them; unknown otherwise."""
    session = read_json(folder / "session.json")
    options = session.get("options") or {}
    ears = session.get("ear_settings") or {}
    config = read_json(folder / "report.json").get("config") or read_json(folder / "config.json")
    asked = {q.split(" (")[0]: a for q, a in (session.get("notes") or {}).items() if a}
    room = asked.pop("Which room is this", "")
    noise = asked.pop("What is making the noise", "")
    notes = [room] if room else []
    notes += [f"{question}: {answer}" for question, answer in asked.items()]

    source_keys = ["mac_tone", "source_tones", "add_tones", "source_wav", "source_output_device", "source_peak"]
    source = {k: options[k] for k in source_keys if options.get(k)}
    if not source and isinstance(config, dict):
        tone_keys = ["frequency_hz", "tone_amplitude", "output_device"]
        source = {k: config[k] for k in tone_keys if config.get(k) is not None}
    setting_keys = ["sample_rate", "block_size", "duration_sec", "realtime_algorithm",
                    "anti_amplitude", "anti_phase_deg", "speakers", "microphone", "max_tones"]
    merged = {**(config if isinstance(config, dict) else {}), **ears}
    settings = {k: merged[k] for k in setting_keys if merged.get(k) not in (None, "")}
    if noise:
        source = {"described": noise, **source}
    return "; ".join(notes) or "unknown", compact(source), compact(settings)


def run_status(folder):
    """Whether a guided session got to its results. Unknown for other kinds of run."""
    if not (folder / "events.jsonl").exists():
        return "unknown"
    report = read_json(folder / "report.json")
    finished = (report.get("ears") or report.get("test") == "quiet") and not report.get("stopped")
    return "complete" if finished else "partial"


def experiment_notes(root):
    """Note texts from origin/main, which can be ahead of the local checkout."""
    def git(*args):
        return subprocess.check_output(["git", "-C", str(root), *args], text=True)
    names = git("ls-tree", "-r", "--name-only", "origin/main", "--", NOTES).split()
    return {name: git("show", f"origin/main:{name}") for name in names}


def index_runs(root, files):
    notes = experiment_notes(root)
    runs = {}
    for path in files:
        runs.setdefault(run_of(path), []).append(path)
    rows = []
    for run, paths in sorted(runs.items()):
        name = Path(run).name
        stamp = re.match(r"(\d{8}-\d{6})", name)
        # A worktree run that only repeats the main folder's files needs no row of its own.
        if not run.startswith(MAIN_RUNS) and all(files[p]["stored_as"].startswith(MAIN_RUNS) for p in paths):
            continue
        date = datetime.strptime(stamp[1], "%Y%m%d-%H%M%S").isoformat(" ") if stamp else "unknown"
        folder = Path(files[paths[0]]["source"]).parents[len(Path(paths[0]).parts) - len(Path(run).parts) - 1]
        room, source, settings = describe(folder)
        mentions = [Path(n).name for n, text in notes.items() if stamp and name in text]
        digest = "".join(f"{files[p]['sha256']}  {p}\n" for p in sorted(paths))
        rows.append({"run": run, "date": date, "status": run_status(folder),
                     "room": room, "noise_source": source, "settings": settings,
                     "experiment_note": " ".join(mentions) or "unknown", "files": len(paths),
                     "bytes": sum(files[p]["bytes"] for p in paths),
                     "checksum": hashlib.sha256(digest.encode()).hexdigest()})
    return rows


def to_csv(rows, fields):
    out = io.StringIO()
    writer = csv.DictWriter(out, fields, lineterminator="\n", extrasaction="ignore")
    writer.writeheader()
    writer.writerows(rows)
    return out.getvalue()


def require_private(api):
    info = api.dataset_info(REPO_ID)
    if info.private is not True:
        sys.exit(f"{REPO_ID} is not private. Nothing was uploaded.")


def remote_hashes(api):
    """{path: sha256 for large files, git sha1 for small ones} as the dataset holds them."""
    entries = api.list_repo_tree(REPO_ID, repo_type="dataset", recursive=True)
    return {e.path: (e.lfs.sha256 if e.lfs else e.blob_id) for e in entries if hasattr(e, "blob_id")}


def matches(entry, remote):
    return remote in (entry["sha256"], entry["git_sha1"])


def backup(root, files):
    from huggingface_hub import CommitOperationAdd, HfApi, hf_hub_download
    api = HfApi()
    api.create_repo(REPO_ID, repo_type="dataset", private=True, exist_ok=True)
    require_private(api)

    remote = remote_hashes(api)
    # Keep rows for files that are no longer on this computer.
    old = {}
    if "index/files.csv" in remote:
        with open(hf_hub_download(REPO_ID, "index/files.csv", repo_type="dataset"), newline="") as handle:
            old = {r["path"]: {**r, "bytes": int(r["bytes"])} for r in csv.DictReader(handle)}

    todo = [p for p, e in files.items() if e["stored_as"] == p and not matches(e, remote.get(p))]
    print(f"Uploading {len(todo)} files")
    for start in range(0, len(todo), 200):
        batch = todo[start:start + 200]
        api.create_commit(REPO_ID, repo_type="dataset", commit_message=f"Back up {len(batch)} files",
                          operations=[CommitOperationAdd(p, files[p]["source"]) for p in batch])
        print(f"  {start + len(batch)}/{len(todo)}", flush=True)

    remote = remote_hashes(api)
    bad = [p for p, e in files.items() if not matches(e, remote.get(e["stored_as"]))]
    if bad:
        sys.exit(f"{len(bad)} files do not match in the dataset, e.g. {bad[:5]}. Index not updated.")
    print(f"Verified {len(files)} local files against the dataset's checksums")

    everything = {**old, **{p: {"path": p, **e} for p, e in files.items()}}
    new_rows = {r["run"]: r for r in index_runs(root, files)}
    if "index/runs.csv" in remote:
        with open(hf_hub_download(REPO_ID, "index/runs.csv", repo_type="dataset"), newline="") as handle:
            new_rows = {**{r["run"]: r for r in csv.DictReader(handle)}, **new_rows}
    runs_csv = to_csv([new_rows[k] for k in sorted(new_rows)], RUN_FIELDS)
    files_csv = to_csv([everything[k] for k in sorted(everything)], FILE_FIELDS)
    api.create_commit(REPO_ID, repo_type="dataset", commit_message="Update the index", operations=[
        CommitOperationAdd("index/runs.csv", runs_csv.encode()),
        CommitOperationAdd("index/files.csv", files_csv.encode())])
    print(f"Indexed {len(new_rows)} runs")


def list_runs(text):
    from huggingface_hub import hf_hub_download
    listing = hf_hub_download(REPO_ID, "index/runs.csv", repo_type="dataset")
    lines = Path(listing).read_text().splitlines()
    print("\n".join([lines[0], *(line for line in lines[1:] if text.lower() in line.lower())]))


def fetch(run, destination):
    from huggingface_hub import hf_hub_download
    listing = hf_hub_download(REPO_ID, "index/files.csv", repo_type="dataset")
    with open(listing, newline="") as handle:
        rows = [r for r in csv.DictReader(handle) if r["path"].startswith(run.rstrip("/") + "/")]
    if not rows:
        sys.exit(f"No files for {run}. Use a value from the run column of the list command.")
    for row in rows:
        cached = Path(hf_hub_download(REPO_ID, row["stored_as"], repo_type="dataset"))
        target = destination / row["path"]
        if hashes(cached)["sha256"] != row["sha256"]:
            sys.exit(f"Checksum mismatch for {row['path']} (changed since it was indexed)")
        if target.exists() and hashes(target)["sha256"] != row["sha256"]:
            sys.exit(f"{target} exists with other content; not overwriting it")
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(cached.read_bytes())
    print(f"Fetched {len(rows)} files into {destination / run}")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", choices=["plan", "backup", "list", "fetch"])
    parser.add_argument("run", nargs="?", help="run to fetch, or text to list")
    parser.add_argument("--root", type=Path, help="checkout holding the recordings")
    parser.add_argument("--into", type=Path, default=Path("fetched-recordings"))
    parser.add_argument("--plan-out", type=Path, help="where plan writes runs.csv")
    args = parser.parse_args()
    if args.command == "list":
        return list_runs(args.run or "")
    if args.command == "fetch":
        if not args.run:
            parser.error("fetch needs a run")
        return fetch(args.run, args.into)

    root = args.root or repo_root()
    files, camera, busy = scan(root)
    unique = {p: e for p, e in files.items() if e["stored_as"] == p}
    print(f"{len(files)} files, {sum(e['bytes'] for e in files.values()) / 1e9:.2f} GB; "
          f"{len(unique)} distinct, {sum(e['bytes'] for e in unique.values()) / 1e9:.2f} GB to store")
    print(f"Only in a worktree: {sum(not p.startswith(MAIN_RUNS) for p in unique)} files")
    print(f"Camera files left out (never uploaded, they can show a face): {len(camera)}")
    print("".join(f"  {path}\n" for path in camera), end="")
    print(f"Files left for next time because they changed in the last 10 minutes: {busy}")
    if args.command == "backup":
        return backup(root, files)
    rows = index_runs(root, files)
    known = {k: sum(r[k] != "unknown" for r in rows) for k in ["room", "noise_source", "experiment_note"]}
    print(f"{len(rows)} runs; known values: {known}")
    if args.plan_out:
        args.plan_out.write_text(to_csv(rows, RUN_FIELDS))


if __name__ == "__main__":
    main()
