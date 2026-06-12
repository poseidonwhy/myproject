import argparse
import sys

def main():
    parser = argparse.ArgumentParser(description="My Project CLI")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    
    args = parser.parse_args()
    
    print("Welcome to myproject!")

if __name__ == "__main__":
    main()