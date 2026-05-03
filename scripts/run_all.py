import subprocess
import time
import sys
import os

# Get absolute path to the project root
ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DASHBOARD_DIR = os.path.join(ROOT_DIR, "apps", "admin_dashboard")
# Use the current Python interpreter (works regardless of venv path)
PYTHON_EXE = sys.executable


def run_service(name, command, cwd):
    """Start a subprocess and return it. Prints errors but does not crash."""
    print(f"[START] Starting {name}...")
    try:
        proc = subprocess.Popen(
            [PYTHON_EXE] + command,
            cwd=cwd,
            # Merge stderr into stdout so errors are visible in the console
            stderr=subprocess.STDOUT,
        )
        return proc
    except Exception as e:
        print(f"[ERROR] Failed to start {name}: {e}")
        return None


def run_django_migrations():
    """Run Django migrate before starting the dashboard."""
    print("[SETUP] Running Django migrations...")
    result = subprocess.run(
        [PYTHON_EXE, "manage.py", "migrate", "--fake-initial", "--noinput"],
        cwd=DASHBOARD_DIR,
        capture_output=True,
        text=True,
    )
    if result.returncode == 0:
        print("[OK] Migrations applied successfully.")
    else:
        print(f"[WARN] Migration output:\n{result.stdout}\n{result.stderr}")


def main():
    services = []
    try:
        # 1. Location Service
        svc = run_service(
            "Location Service",
            ["backend/location_service/main.py"],
            ROOT_DIR,
        )
        if svc:
            services.append(svc)
        time.sleep(2)

        # 2. API Gateway
        svc = run_service(
            "API Gateway",
            ["-m", "uvicorn", "backend.gateway.main:app", "--port", "8000"],
            ROOT_DIR,
        )
        if svc:
            services.append(svc)
        time.sleep(2)

        # 3. Admin Dashboard (Django) — run from apps/admin_dashboard/
        run_django_migrations()
        svc = run_service(
            "Admin Dashboard",
            ["manage.py", "runserver", "8080"],
            DASHBOARD_DIR,
        )
        if svc:
            services.append(svc)
        time.sleep(2)

        # 4. GPS Simulator
        svc = run_service(
            "GPS Simulator",
            ["scripts/gps_simulator.py"],
            ROOT_DIR,
        )
        if svc:
            services.append(svc)

        print("\n[OK] All services are running!")
        print("[INFO] Dashboard: http://localhost:8080/fleet/")
        print("[INFO] API Docs:  http://localhost:8000/docs")
        print("\nPress Ctrl+C to stop all services.")

        while True:
            time.sleep(1)

    except KeyboardInterrupt:
        print("\n[STOP] Stopping all services...")
        for s in services:
            s.terminate()
        print("[OK] Shutdown complete.")


if __name__ == "__main__":
    main()
