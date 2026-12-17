# The OSF validator tests run in their own workflow (.github/workflows/osf-validator.yml)
# with `python -m unittest discover -s tests` and their own dependencies.
# Keep the repository-wide `pytest` run (.github/workflows/test.yml) from collecting them.
collect_ignore = ["tests"]
