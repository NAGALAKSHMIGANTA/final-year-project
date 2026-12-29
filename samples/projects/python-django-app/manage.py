#!/usr/bin/env python
import os
import sys


def main() -> None:
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
    print("Django management stub:", sys.argv[1:])


if __name__ == "__main__":
    main()
