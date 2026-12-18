"""Filesystem, Git, and TeX-process adapters for dependency snapshots."""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Optional

from ..domain.config import TexDependency
from ..domain.tex_dependencies import InstalledFile, TexReceipt, sha256_bytes

_DIGEST = re.compile(r"^[0-9a-f]{64}$")


class GitTexSourceFetcher:
    """Fetch exact Git commits without consulting another local checkout."""

    def fetch(self, repository: str, commit: str, destination: Path) -> str:
        """Fetch one commit into a new folder and return the commit checked out there.

        The fetch is shallow and names the commit itself, so the remote must serve it by its digest.
        """
        destination.mkdir(parents=True, exist_ok=False)
        self._run(["git", "init", "--quiet"], destination)
        self._run(["git", "remote", "add", "origin", repository], destination)
        self._run(["git", "fetch", "--quiet", "--depth", "1", "origin", commit], destination)
        self._run(["git", "checkout", "--quiet", "--detach", "FETCH_HEAD"], destination)
        return self._run(["git", "rev-parse", "HEAD"], destination).stdout.strip()

    @staticmethod
    def _run(args: list[str], cwd: Path) -> subprocess.CompletedProcess[str]:
        """Run one Git command, and raise ``RuntimeError`` with its message when it fails."""
        result = subprocess.run(
            args,
            cwd=cwd,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
        if result.returncode != 0:
            message = result.stderr.strip() or result.stdout.strip() or "Git command failed."
            raise RuntimeError(message)
        return result


class KpsewhichTexPathResolver:
    """Resolve TeX entry points with one managed TEXMFHOME."""

    def resolve(self, texmf_root: Path, entrypoint: str) -> Optional[Path]:
        """Return the path that ``kpsewhich`` gives for an entry point, or ``None`` without a match.

        ``TEXMFHOME`` names the managed tree for this call. The other trees of the TeX installation
        remain visible, so the caller checks that the path lies in the managed tree.
        """
        environment = os.environ.copy()
        environment["TEXMFHOME"] = str(texmf_root.resolve(strict=True))
        result = subprocess.run(
            ["kpsewhich", entrypoint],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
            env=environment,
        )
        if result.returncode != 0 or not result.stdout.strip():
            return None
        return Path(result.stdout.strip())


class L3BuildTexPackageBuilder:
    """Install an l3build package through its ordinary runtime target."""

    def install(self, dependency: TexDependency, checkout: Path, texmf_root: Path) -> None:
        """Install the package of a checkout into ``texmf_root``.

        Raises ``RuntimeError`` with the output of ``l3build`` when the installation fails.
        """
        texmf_root.mkdir(parents=True, exist_ok=True)
        result = subprocess.run(
            ["l3build", "install", "--texmfhome", str(texmf_root.resolve())],
            cwd=checkout,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
        if result.returncode != 0:
            message = result.stderr.strip() or result.stdout.strip()
            raise RuntimeError(
                f"{dependency.name}: l3build installation failed"
                + (f": {message}" if message else ".")
            )


class FileTexSnapshotStore:
    """Store content-addressed snapshots and publish their active pointer.

    Every method that takes ``state_root`` works below that folder: the state folder of the
    workspace, which the configuration key ``state_dir`` places below the workspace root.
    """

    def create_stage(self, state_root: Path) -> Path:
        """Create an empty staging folder, where one installation is assembled."""
        staging_root = state_root / "tex-staging"
        staging_root.mkdir(parents=True, exist_ok=True)
        return Path(tempfile.mkdtemp(prefix="install-", dir=staging_root))

    def manifest(self, root: Path) -> tuple[InstalledFile, ...]:
        """Return the path and the digest of every file of a tree, sorted by path.

        A symbolic link or a special file raises ``ValueError``, since a digest cannot pin its
        target.
        """
        if not root.is_dir():
            return ()
        files: list[InstalledFile] = []
        for path in sorted(root.rglob("*")):
            if path.is_symlink():
                raise ValueError(f"Managed TeX trees may not contain symlinks: {path}")
            if path.is_dir():
                continue
            if not path.is_file():
                raise ValueError(f"Unsupported filesystem entry in managed TeX tree: {path}")
            files.append(
                InstalledFile(
                    path=path.relative_to(root).as_posix(),
                    sha256=sha256_bytes(path.read_bytes()),
                )
            )
        return tuple(files)

    def merge_tree(self, source: Path, destination: Path) -> None:
        """Copy the files of ``source`` into ``destination``.

        An existing target raises ``FileExistsError``: no package replaces a file of another one.
        """
        for path in sorted(source.rglob("*")):
            if path.is_symlink():
                raise ValueError(f"Managed TeX trees may not contain symlinks: {path}")
            if path.is_dir():
                continue
            relative = path.relative_to(source)
            target = destination / relative
            if target.exists():
                raise FileExistsError(
                    f"Refusing to overwrite installed path {relative.as_posix()}."
                )
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(path, target)

    def write_receipt(self, path: Path, receipt: TexReceipt) -> None:
        """Write the receipt of a snapshot as JSON with sorted keys."""
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            json.dumps(receipt.to_dict(), indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )

    def read_receipt(self, path: Path) -> TexReceipt:
        """Read the receipt of a snapshot.

        Raises ``StaleTexReceiptError`` for a receipt written in another format, and ``ValueError``
        for a file that holds no JSON object.
        """
        data = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            raise ValueError("The TeX receipt must contain a JSON object.")
        return TexReceipt.from_dict(data)

    def snapshot_path(self, state_root: Path, digest: str) -> Path:
        """Return the folder of the snapshot that a digest identifies, existing or not.

        The digest becomes a folder name, so any other text than 64 hexadecimal characters raises
        ``ValueError``.
        """
        if not _DIGEST.fullmatch(digest):
            raise ValueError(
                "A TeX snapshot digest must contain 64 lowercase hexadecimal characters."
            )
        return state_root / "tex-snapshots" / digest

    def read_active_digest(self, state_root: Path) -> Optional[str]:
        """Return the digest of the selected snapshot, or ``None`` without a valid pointer."""
        pointer = state_root / "tex-current"
        if not pointer.is_file():
            return None
        value = pointer.read_text(encoding="utf-8").strip()
        if not _DIGEST.fullmatch(value):
            return None
        return value

    def publish(self, state_root: Path, digest: str, staged_snapshot: Path) -> Path:
        """Move a staged snapshot to its final folder, then select it.

        The pointer changes after the move, so it never names an incomplete snapshot.
        """
        destination = self.snapshot_path(state_root, digest)
        destination.parent.mkdir(parents=True, exist_ok=True)
        if destination.exists():
            raise FileExistsError(f"Snapshot already exists: {destination}")
        os.replace(staged_snapshot, destination)
        self._write_pointer(state_root, digest)
        return destination

    def select_existing(self, state_root: Path, digest: str) -> Path:
        """Select a snapshot that is already published, and return its folder.

        Raises ``FileNotFoundError`` when no snapshot has this digest.
        """
        snapshot = self.snapshot_path(state_root, digest)
        if not snapshot.is_dir():
            raise FileNotFoundError(snapshot)
        if self.read_active_digest(state_root) != digest:
            self._write_pointer(state_root, digest)
        return snapshot

    def remove_tree(self, path: Path) -> None:
        shutil.rmtree(path, ignore_errors=True)

    @staticmethod
    def _write_pointer(state_root: Path, digest: str) -> None:
        """Replace the pointer ``tex-current`` in one step.

        A temporary file of the same folder is written, flushed to disk and renamed, so that a
        reader finds either the former digest or the new one.
        """
        if not _DIGEST.fullmatch(digest):
            raise ValueError(
                "A TeX snapshot digest must contain 64 lowercase hexadecimal characters."
            )
        state_root.mkdir(parents=True, exist_ok=True)
        pointer = state_root / "tex-current"
        descriptor, temporary_name = tempfile.mkstemp(prefix="tex-current-", dir=state_root)
        temporary = Path(temporary_name)
        try:
            with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
                handle.write(digest + "\n")
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(temporary, pointer)
        finally:
            if temporary.exists():
                temporary.unlink()
