import platform
import ctypes
import os
import sys

def debug_opus():
    print(f"Python Version: {sys.version}")
    print(f"Platform: {platform.platform()}")
    print(f"Machine: {platform.machine()}")
    print(f"Processor: {platform.processor()}")
    
    opus_path = '/opt/homebrew/lib/libopus.dylib'
    print(f"Checking path: {opus_path}")
    
    if os.path.exists(opus_path):
        print(f"File exists at {opus_path}")
        try:
            lib = ctypes.CDLL(opus_path)
            print(f"Successfully loaded library via ctypes: {lib}")
        except OSError as e:
            print(f"Failed to load library: {e}")
            print("This usually indicates an architecture mismatch (e.g., trying to load ARM64 lib in x86_64 Python).")
    else:
        print("File does not exist.")

if __name__ == "__main__":
    debug_opus()
