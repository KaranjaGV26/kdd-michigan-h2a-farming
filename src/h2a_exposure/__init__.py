"""County-level forecast of Michigan H-2A labor demand from crop acreage, reliance gap, archetypes and AEWR wage-bill exposure (CIS-635 KDD project)"""

from importlib.metadata import PackageNotFoundError, version

try:
    __version__ = version("kdd-michigan-h2a-farming")
except PackageNotFoundError:  # running from a source tree that was never installed
    __version__ = "0.0.0"
