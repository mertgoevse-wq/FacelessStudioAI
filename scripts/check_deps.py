import importlib.util
import subprocess
import sys


def check_dependencies() -> None:
    print("Checking dependencies...")

    # Check pyttsx3
    if importlib.util.find_spec("pyttsx3") is not None:
        print("pyttsx3: Available")
    else:
        print("pyttsx3: Missing, installing...")
        subprocess.run([sys.executable, "-m", "pip", "install", "pyttsx3"], check=False)

    # Check requests
    if importlib.util.find_spec("requests") is not None:
        print("requests: Available")
    else:
        print("requests: Missing, installing...")
        subprocess.run([sys.executable, "-m", "pip", "install", "requests"], check=False)


if __name__ == "__main__":
    check_dependencies()