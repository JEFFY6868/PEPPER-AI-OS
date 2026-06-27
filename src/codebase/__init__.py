"""Codebase understanding subsystem for Pepper AI OS."""

from .exceptions import CodebaseError, RepositoryNotFoundError, UnsupportedFileError, WorkspaceRequiredError
from .indexer import RepositoryIndexer
from .manager import CodebaseManager
from .models import FileReadResult, IndexEntry, ProjectSummary, RepositoryIndex, SearchItem, SearchResult, SymbolInfo
from .parser import PythonSymbolParser
from .reader import FileReader
from .search import RepositorySearcher
from .symbols import SymbolIndex

__all__ = [
    "CodebaseError",
    "CodebaseManager",
    "FileReadResult",
    "FileReader",
    "IndexEntry",
    "ProjectSummary",
    "PythonSymbolParser",
    "RepositoryIndex",
    "RepositoryIndexer",
    "RepositoryNotFoundError",
    "RepositorySearcher",
    "SearchItem",
    "SearchResult",
    "SymbolIndex",
    "SymbolInfo",
    "UnsupportedFileError",
    "WorkspaceRequiredError",
]
