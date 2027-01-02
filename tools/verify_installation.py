# SPDX-License-Identifier: AGPL-3.0-only
# 2026-12-27 | gpt-6-luna | Verify clean jobs import the installed candidate package.
"""Fail CI if an installed distribution resolves to the checkout or an unexpected version."""
from importlib.metadata import distribution
from pathlib import Path
import sys
import sysconfig

import openetf_lab


def main():
    """Check release metadata and the actual module location after installation."""
    package = distribution("openetf-lab")
    module_path = Path(openetf_lab.__file__).resolve()
    install_root = Path(package.locate_file("")).resolve()
    checkout = Path.cwd().resolve()
    source_package = (checkout / "src" / "openetf_lab").resolve()
    install_roots = {
        Path(sysconfig.get_paths()[name]).resolve()
        for name in ("purelib", "platlib")
        if sysconfig.get_paths().get(name)
    }
    if package.version != "0.1.0":
        raise SystemExit(f"unexpected package version: {package.version}")
    if package.metadata["License-Expression"] != "AGPL-3.0-only":
        raise SystemExit("installed package has an unexpected license expression")
    if not any(module_path.is_relative_to(root) for root in install_roots):
        raise SystemExit(f"module is outside Python installation paths: {module_path}")
    if module_path == source_package or source_package in module_path.parents:
        raise SystemExit(f"module resolved from the source tree: {module_path}")
    if not module_path.is_relative_to(install_root):
        raise SystemExit(f"module is outside the distribution root: {module_path}")
    for name in ("LICENSE", "NOTICE"):
        matches = [path for path in package.files if path.name == name and "licenses" in path.parts]
        if len(matches) != 1 or not matches[0].locate().is_file():
            raise SystemExit(f"installed distribution is missing {name}")
    print(f"Python {sys.version.split()[0]} | {package.version} | {module_path}")


if __name__ == "__main__":
    main()
