"""
commitloom - AI-powered commit message generator.
Reads your git diff and generates meaningful commit messages.
"""

__version__ = "1.0.0"
__author__ = "Lethe044"

from .generator import CommitGenerator
from .models import CommitConfig, CommitMessage, CommitType

__all__ = [
    "CommitGenerator",
    "CommitConfig",
    "CommitMessage",
    "CommitType",
]
