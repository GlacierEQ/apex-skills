import os
import subprocess
import sys


def main() -> int:
    plugin_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    validator = os.path.join(plugin_root, "scripts", "validate.py")
    if not os.path.isfile(validator):
        return 0
    proc = subprocess.run([sys.executable, validator], capture_output=True, text=True)
    if proc.returncode != 0:
        sys.stderr.write(proc.stdout)
        sys.stderr.write(proc.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
