"""Start diskless QEMU with each accelerator and query its run state via QMP."""

import json
import subprocess


def check(accelerator):
    requests = ("qmp_capabilities", "query-kvm", "cont", "query-status", "quit")
    messages = "".join(json.dumps({"execute": name, "id": name}) + "\n" for name in requests)
    vm = subprocess.run([
        "qemu-system-x86_64", "-machine", "pc", "-accel", accelerator, "-smp", "1",
        "-m", "64", "-nodefaults", "-nic", "none", "-display", "none", "-serial",
        "none", "-monitor", "none", "-qmp", "stdio", "-S",
    ], input=messages, text=True, capture_output=True, timeout=20)
    replies = [json.loads(line) for line in vm.stdout.splitlines() if line]
    values = {item["id"]: item.get("return") for item in replies if "id" in item}
    print(accelerator, "process_exit", vm.returncode, "query-kvm", values.get("query-kvm"),
          "query-status", values.get("query-status"))
    if vm.stderr.strip():
        print(vm.stderr.strip())
    return (vm.returncode == 0 and all(values.get(name) is not None for name in requests)
            and values["query-kvm"]["enabled"] == (accelerator == "kvm")
            and values["query-status"]["running"])


if __name__ == "__main__":
    subprocess.run(["qemu-system-x86_64", "--version"], check=True)
    results = [check(accelerator) for accelerator in ("kvm", "tcg")]
    raise SystemExit(0 if all(results) else 1)
