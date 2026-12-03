import os
import sys

def check_dependencies():
    print("Checking dependencies...")
    try:
        import pyttsx3
        print("pyttsx3: Available")
    except ImportError:
        print("pyttsx3: Missing, installing...")
        os.system(f"{sys.executable} -m pip install pyttsx3")

    try:
        import requests
        print("requests: Available")
    except ImportError:
        os.system(f"{sys.executable} -m pip install requests")

if __name__ == "__main__":
    check_dependencies()
