import subprocess
import sys

def run():
    result = subprocess.run(["alembic", "upgrade", "head"], check=False)
    sys.exit(result.returncode)

def generate():
    import sys
    message = sys.argv[1] if len(sys.argv) > 1 else "auto"
    result = subprocess.run(
        ["alembic", "revision", "--autogenerate", "-m", message],
        check=False,
    )
    sys.exit(result.returncode)

if __name__ == "__main__":
    run()