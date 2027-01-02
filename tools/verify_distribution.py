# SPDX-License-Identifier: AGPL-3.0-only
# 2026-12-27 | Codex (GPT-6) | Verify license metadata and verbatim notices in both distributions.
"""Check candidate distributions without extracting archive members."""
from email.parser import BytesParser
from hashlib import sha256
from pathlib import Path, PurePosixPath
import sys
import tarfile
import zipfile


def verify_archive(path, files, notes, source_distribution):
    """Validate archive paths, PEP 639 fields, and license contents."""
    for name in files:
        parts = PurePosixPath(name)
        if parts.is_absolute() or ".." in parts.parts or "\\" in name:
            raise ValueError(f"unsafe archive path: {name}")
        if set(parts.parts) & {".git", "reports", "data", "__pycache__", ".env"}:
            raise ValueError(f"unexpected archive path: {name}")
    if source_distribution:
        # 2026-12-27 | gpt-6-luna | Keep README screenshot links present in the source distribution.
        required_images = {
            "openetf_lab-0.1.0/docs/assets/synthetic-demo-desktop.png",
            "openetf_lab-0.1.0/docs/assets/synthetic-demo-mobile.png",
        }
        if not required_images.issubset(files):
            raise ValueError("source distribution is missing synthetic dashboard screenshots")
        root = "openetf_lab-0.1.0/"
        metadata = [files[root + "PKG-INFO"]]
        metadata.extend(value for name, value in files.items() if name.endswith(".egg-info/PKG-INFO"))
        notice_root = root
    else:
        root = "openetf_lab-0.1.0.dist-info/"
        metadata = [files[root + "METADATA"]]
        notice_root = root + "licenses/"
    for raw in metadata:
        message = BytesParser().parsebytes(raw)
        if tuple(map(int, message["Metadata-Version"].split("."))) < (2, 4):
            raise ValueError("expected metadata version 2.4 or newer")
        if message["License-Expression"] != "AGPL-3.0-only":
            raise ValueError("incorrect license expression")
        if set(message.get_all("License-File", [])) != set(notes):
            raise ValueError("incorrect license file fields")
    for name, value in notes.items():
        if files[notice_root + name] != value:
            raise ValueError(f"incorrect contents for {name}")
    print(f"{path.name} | {len(files)} files | SHA-256 {sha256(path.read_bytes()).hexdigest()}")


def main(directory):
    """Read exactly the candidate wheel and sdist in the supplied directory."""
    root = Path(__file__).resolve().parents[1]
    notes = {name: (root / name).read_bytes() for name in ("LICENSE", "NOTICE")}
    wheel = directory / "openetf_lab-0.1.0-py3-none-any.whl"
    with zipfile.ZipFile(wheel) as archive:
        verify_archive(wheel, {name: archive.read(name) for name in archive.namelist()},
                       notes, False)
    sdist = directory / "openetf_lab-0.1.0.tar.gz"
    with tarfile.open(sdist, "r:gz") as archive:
        files = {}
        for member in archive.getmembers():
            if member.isfile():
                files[member.name] = archive.extractfile(member).read()
            elif not member.isdir():
                raise ValueError(f"unexpected archive member: {member.name}")
        verify_archive(sdist, files, notes, True)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
