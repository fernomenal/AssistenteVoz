"""
Launcher script to start all parts (parte1.py, parte2.py, parte3.py)
Run with the same Python interpreter used for this workspace.
"""
import subprocess
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent
SCRIPTS = ["parte1.py", "parte2.py", "parte3.py"]

def main():
    """By default run scripts sequentially. Use --parallel to run concurrently."""
    exe = sys.executable
    parallel = False
    if len(sys.argv) > 1 and sys.argv[1] == '--parallel':
        parallel = True

    if parallel:
        procs = []
        for s in SCRIPTS:
            p = BASE / s
            if p.exists():
                try:
                    proc = subprocess.Popen([exe, str(p)], cwd=str(BASE))
                    procs.append((s, proc))
                    print(f"Started {s} (pid={proc.pid})")
                except Exception as e:
                    print(f"Failed to start {s}: {e}")
            else:
                print(f"Script not found: {s}")
        print("All start attempts launched (parallel).")
        return 0

    # Sequential mode: start each script and wait for it to finish before starting the next
    for s in SCRIPTS:
        p = BASE / s
        if not p.exists():
            print(f"Script not found: {s}")
            continue
        try:
            print(f"Starting {s}...")
            proc = subprocess.Popen([exe, str(p)], cwd=str(BASE))
            exit_code = proc.wait()
            print(f"{s} exited with code {exit_code}")
        except Exception as e:
            print(f"Failed to run {s}: {e}")

    print("All scripts executed sequentially.")
    return 0

if __name__ == '__main__':
    sys.exit(main())
