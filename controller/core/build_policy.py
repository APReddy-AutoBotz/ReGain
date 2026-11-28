"""Build the policy or guard shared library for HOST-ONLY tests."""

import argparse
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tempfile


ROOT = Path(__file__).resolve().parents[2]
SOURCES = {"policy": ROOT / "controller/core/policy.cpp", "guard": ROOT / "controller/supervision/guard.cpp"}


def library_path(component="policy"):
    extension = ".dll" if os.name == "nt" else ".dylib" if sys.platform == "darwin" else ".so"
    return ROOT / "build" / (component + extension)


def build_shared(source, output):
    """Build a local library without writing generated files into source directories."""
    source, output = Path(source).resolve(strict=True), Path(output).resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        tmp = Path(tmp)
        artifact = tmp / output.name
        if os.name == "nt":
            if platform.machine().lower() not in {"amd64", "x86_64"}:
                raise SystemExit("Windows host build requires x86_64")
            if ndk := os.environ.get("ANDROID_NDK_HOME"):
                tool_dir = Path(ndk) / "toolchains/llvm/prebuilt/windows-x86_64/bin"
            elif compiler := shutil.which("clang++"):
                tool_dir = Path(compiler).parent
            else:
                raise SystemExit("Set ANDROID_NDK_HOME to the installed NDK, or add Clang and LLD to PATH.")
            compiler = str(tool_dir / "clang++.exe")
            linker = str(tool_dir / "ld.lld.exe")
            # The arithmetic-only DLL has no CRT startup. Clang emits this COFF
            # marker for floating-point operations; the QNX build uses its own runtime.
            marker = tmp / "float_marker.cpp"
            marker.write_text('extern "C" { int _fltused = 0; }\n', encoding="ascii")
            flags = [compiler, "--target=x86_64-pc-windows-msvc", "-std=c++17", "-O2",
                     "-ffreestanding", "-fno-exceptions", "-fno-rtti", "-Wall", "-Wextra", "-Werror", "-c"]
            commands = [
                [*flags, str(source), "-o", str(tmp / "core.obj")],
                [*flags, str(marker), "-o", str(tmp / "marker.obj")],
                [linker, "-flavor", "link", "/machine:x64", "/dll", "/noentry", "/nodefaultlib",
                 "/timestamp:0", "/out:" + str(artifact), str(tmp / "core.obj"), str(tmp / "marker.obj")],
            ]
        else:
            commands = [[os.environ.get("CXX", "c++"), "-std=c++17", "-O2", "-fPIC",
                         "-dynamiclib" if sys.platform == "darwin" else "-shared", "-Wall",
                         "-Wextra", "-Werror", str(source), "-o", str(artifact)]]
        for command in commands:
            print(subprocess.list2cmdline(command), flush=True)
            subprocess.run(command, check=True)
        artifact.replace(output)
    return commands


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("component", choices=SOURCES)
    component = parser.parse_args().component
    build_shared(SOURCES[component], library_path(component))
