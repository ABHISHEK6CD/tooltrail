"""Lets you run `python -m tooltrail ...` when the `tooltrail` command is not on your PATH."""
from tooltrail.cli import main

raise SystemExit(main())
