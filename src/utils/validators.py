"""
Validators for AutoBook application.
Provides robust file validation with corruption detection.
"""

import os
import logging
from pathlib import Path
from typing import Tuple, Optional, List, Dict, Any
from dataclasses import dataclass
from enum import Enum

logger = logging.getLogger(__name__)


class ValidationErrorCode(Enum):
    """Error codes for validation failures."""
    FILE_NOT_FOUND = "FILE_NOT_FOUND"
    PERMISSION_DENIED_READ = "PERMISSION_DENIED_READ"
    PERMISSION_DENIED_WRITE = "PERMISSION_DENIED_WRITE"
    FILE_EMPTY = "FILE_EMPTY"
    FILE_CORRUPTED = "FILE_CORRUPTED"
    INVALID_FORMAT = "INVALID_FORMAT"
    FILE_TOO_LARGE = "FILE_TOO_LARGE"
    FILE_TOO_SMALL = "FILE_TOO_SMALL"
    DIRECTORY_NOT_FOUND = "DIRECTORY_NOT_FOUND"
    INSUFFICIENT_SPACE = "INSUFFICIENT_SPACE"


@dataclass
class ValidationResult:
    """Result of file validation."""
    is_valid: bool
    error_code: Optional[ValidationErrorCode] = None
    error_message: Optional[str] = None
    warnings: List[str] = None
    file_info: Dict[str, Any] = None

    def __post_init__(self):
        if self.warnings is None:
            self.warnings = []
        if self.file_info is None:
            self.file_info = {}


# Magic bytes for file type detection
FILE_SIGNATURES = {
    'jpeg': [b'\xFF\xD8\xFF'],
    'png': [b'\x89PNG\r\n\x1a\n'],
    'gif': [b'GIF87a', b'GIF89a'],
    'bmp': [b'BM'],
    'webp': [b'RIFF'],  # Need to check for WEBP after
    'pdf': [b'%PDF-'],
    'docx': [b'PK\x03\x04'],  # ZIP-based
    'xlsx': [b'PK\x03\x04'],  # ZIP-based
}

# Supported image extensions
IMAGE_EXTENSIONS = ['.jpg', '.jpeg', '.png', '.gif', '.bmp', '.webp', '.tiff', '.tif']


def validate_file(
    file_path: str,
    check_content: bool = True,
    min_size_bytes: int = 100,
    max_size_mb: float = 500.0
) -> ValidationResult:
    """
    Validate a file exists and is readable.

    Args:
        file_path: Path to file
        check_content: Verify magic bytes
        min_size_bytes: Minimum file size
        max_size_mb: Maximum file size in MB

    Returns:
        ValidationResult with validation status
    """
    path = Path(file_path)

    # Check existence
    if not path.exists():
        return ValidationResult(
            is_valid=False,
            error_code=ValidationErrorCode.FILE_NOT_FOUND,
            error_message=f"File not found: {file_path}"
        )

    if not path.is_file():
        return ValidationResult(
            is_valid=False,
            error_code=ValidationErrorCode.INVALID_FORMAT,
            error_message=f"Not a file: {file_path}"
        )

    # Check read permission
    if not os.access(path, os.R_OK):
        return ValidationResult(
            is_valid=False,
            error_code=ValidationErrorCode.PERMISSION_DENIED_READ,
            error_message=f"Permission denied: {file_path}"
        )

    # Check file size
    try:
        size = path.stat().st_size
    except Exception as e:
        return ValidationResult(
            is_valid=False,
            error_code=ValidationErrorCode.PERMISSION_DENIED_READ,
            error_message=f"Cannot read file stats: {e}"
        )

    if size == 0:
        return ValidationResult(
            is_valid=False,
            error_code=ValidationErrorCode.FILE_EMPTY,
            error_message="File is empty (0 bytes)"
        )

    if size < min_size_bytes:
        return ValidationResult(
            is_valid=False,
            error_code=ValidationErrorCode.FILE_TOO_SMALL,
            error_message=f"File too small ({size} bytes) - likely corrupted"
        )

    max_size_bytes = max_size_mb * 1024 * 1024
    if size > max_size_bytes:
        return ValidationResult(
            is_valid=False,
            error_code=ValidationErrorCode.FILE_TOO_LARGE,
            error_message=f"File too large: {size / (1024*1024):.1f} MB (max {max_size_mb} MB)"
        )

    return ValidationResult(
        is_valid=True,
        file_info={'size_bytes': size, 'path': str(path)}
    )


def validate_image(
    file_path: str,
    min_size_bytes: int = 1024,
    max_size_mb: float = 100.0
) -> ValidationResult:
    """
    Validate an image file with format detection.

    Args:
        file_path: Path to image file
        min_size_bytes: Minimum file size (default 1KB)
        max_size_mb: Maximum file size in MB

    Returns:
        ValidationResult with detected format
    """
    # Basic validation first
    result = validate_file(file_path, min_size_bytes=min_size_bytes, max_size_mb=max_size_mb)
    if not result.is_valid:
        return result

    path = Path(file_path)
    warnings = []

    # Check extension
    ext = path.suffix.lower()
    if ext not in IMAGE_EXTENSIONS:
        return ValidationResult(
            is_valid=False,
            error_code=ValidationErrorCode.INVALID_FORMAT,
            error_message=f"Unsupported image format: {ext}"
        )

    # Check magic bytes
    try:
        with open(path, 'rb') as f:
            header = f.read(16)

        detected_format = None

        # Check against known signatures
        for fmt, signatures in FILE_SIGNATURES.items():
            if fmt not in ['jpeg', 'png', 'gif', 'bmp', 'webp']:
                continue
            for sig in signatures:
                if header.startswith(sig):
                    detected_format = fmt
                    break
            if detected_format:
                break

        # Special check for WEBP (RIFF....WEBP)
        if header.startswith(b'RIFF') and b'WEBP' in header:
            detected_format = 'webp'

        if detected_format is None:
            return ValidationResult(
                is_valid=False,
                error_code=ValidationErrorCode.FILE_CORRUPTED,
                error_message="Invalid image format (corrupted header)"
            )

        # Verify with PIL if available
        try:
            from PIL import Image
            with Image.open(path) as img:
                img.verify()
        except ImportError:
            warnings.append("PIL not available for deep validation")
        except Exception as e:
            return ValidationResult(
                is_valid=False,
                error_code=ValidationErrorCode.FILE_CORRUPTED,
                error_message=f"Image corrupted: {e}"
            )

    except PermissionError:
        return ValidationResult(
            is_valid=False,
            error_code=ValidationErrorCode.PERMISSION_DENIED_READ,
            error_message=f"Permission denied: {file_path}"
        )
    except Exception as e:
        return ValidationResult(
            is_valid=False,
            error_code=ValidationErrorCode.FILE_CORRUPTED,
            error_message=f"Error reading file: {e}"
        )

    return ValidationResult(
        is_valid=True,
        warnings=warnings,
        file_info={
            'size_bytes': path.stat().st_size,
            'format': detected_format,
            'extension': ext
        }
    )


def validate_directory(
    dir_path: str,
    create_if_missing: bool = False,
    check_writable: bool = True
) -> ValidationResult:
    """
    Validate a directory exists and is accessible.

    Args:
        dir_path: Path to directory
        create_if_missing: Create directory if it doesn't exist
        check_writable: Check write permissions

    Returns:
        ValidationResult with directory info
    """
    path = Path(dir_path)

    # Create if missing
    if not path.exists():
        if create_if_missing:
            try:
                path.mkdir(parents=True, exist_ok=True)
            except PermissionError:
                return ValidationResult(
                    is_valid=False,
                    error_code=ValidationErrorCode.PERMISSION_DENIED_WRITE,
                    error_message=f"Cannot create directory: {dir_path}"
                )
            except Exception as e:
                return ValidationResult(
                    is_valid=False,
                    error_code=ValidationErrorCode.DIRECTORY_NOT_FOUND,
                    error_message=f"Error creating directory: {e}"
                )
        else:
            return ValidationResult(
                is_valid=False,
                error_code=ValidationErrorCode.DIRECTORY_NOT_FOUND,
                error_message=f"Directory not found: {dir_path}"
            )

    if not path.is_dir():
        return ValidationResult(
            is_valid=False,
            error_code=ValidationErrorCode.INVALID_FORMAT,
            error_message=f"Path is not a directory: {dir_path}"
        )

    # Check read permission
    if not os.access(path, os.R_OK):
        return ValidationResult(
            is_valid=False,
            error_code=ValidationErrorCode.PERMISSION_DENIED_READ,
            error_message=f"Permission denied (read): {dir_path}"
        )

    # Check write permission
    if check_writable and not os.access(path, os.W_OK):
        return ValidationResult(
            is_valid=False,
            error_code=ValidationErrorCode.PERMISSION_DENIED_WRITE,
            error_message=f"Permission denied (write): {dir_path}"
        )

    return ValidationResult(
        is_valid=True,
        file_info={'path': str(path)}
    )


def validate_output_path(file_path: str) -> ValidationResult:
    """
    Validate that output path is writable.

    Args:
        file_path: Path for output file

    Returns:
        ValidationResult
    """
    path = Path(file_path)
    parent = path.parent

    # Check parent directory
    result = validate_directory(str(parent), create_if_missing=True, check_writable=True)
    if not result.is_valid:
        return result

    # Check if file exists and is writable
    if path.exists():
        if not os.access(path, os.W_OK):
            return ValidationResult(
                is_valid=False,
                error_code=ValidationErrorCode.PERMISSION_DENIED_WRITE,
                error_message=f"Cannot overwrite file: {file_path}"
            )

    return ValidationResult(
        is_valid=True,
        file_info={'path': str(path), 'parent': str(parent)}
    )


def validate_disk_space(
    path: str,
    required_mb: float = 100.0
) -> ValidationResult:
    """
    Check if there's enough disk space.

    Args:
        path: Path to check (uses the volume containing this path)
        required_mb: Required space in MB

    Returns:
        ValidationResult with space info
    """
    import shutil

    try:
        path_obj = Path(path)
        # Get the root of the path for disk space check
        check_path = path_obj if path_obj.exists() else path_obj.parent
        while not check_path.exists() and check_path.parent != check_path:
            check_path = check_path.parent

        usage = shutil.disk_usage(str(check_path))
        free_mb = usage.free / (1024 * 1024)

        if free_mb < required_mb:
            return ValidationResult(
                is_valid=False,
                error_code=ValidationErrorCode.INSUFFICIENT_SPACE,
                error_message=f"Insufficient disk space: {free_mb:.1f} MB available, {required_mb:.1f} MB required"
            )

        return ValidationResult(
            is_valid=True,
            file_info={
                'free_mb': free_mb,
                'total_mb': usage.total / (1024 * 1024),
                'used_mb': usage.used / (1024 * 1024)
            }
        )

    except Exception as e:
        return ValidationResult(
            is_valid=False,
            error_code=ValidationErrorCode.PERMISSION_DENIED_READ,
            error_message=f"Cannot check disk space: {e}"
        )


def collect_images(
    directory: str,
    recursive: bool = True,
    extensions: Optional[List[str]] = None,
    max_files: int = 10000,
    max_depth: int = 50
) -> Tuple[List[Path], List[str]]:
    """
    Collect image files from directory with validation.

    Args:
        directory: Source directory
        recursive: Search subdirectories
        extensions: File extensions to include
        max_files: Maximum number of files to collect
        max_depth: Maximum recursion depth

    Returns:
        Tuple of (valid_files, errors)
    """
    if extensions is None:
        extensions = IMAGE_EXTENSIONS

    dir_path = Path(directory)
    valid_files = []
    errors = []

    # Validate directory
    result = validate_directory(directory, check_writable=False)
    if not result.is_valid:
        return [], [result.error_message]

    # Track visited paths to detect symlink loops
    visited = set()

    def scan_directory(path: Path, depth: int = 0):
        if depth > max_depth:
            errors.append(f"Max depth exceeded at: {path}")
            return

        if len(valid_files) >= max_files:
            return

        # Resolve to detect symlink loops
        try:
            resolved = path.resolve()
            if resolved in visited:
                errors.append(f"Symlink loop detected: {path}")
                return
            visited.add(resolved)
        except Exception:
            pass

        try:
            for item in path.iterdir():
                if len(valid_files) >= max_files:
                    break

                if item.is_file():
                    if item.suffix.lower() in extensions:
                        valid_files.append(item)
                elif item.is_dir() and recursive:
                    scan_directory(item, depth + 1)

        except PermissionError:
            errors.append(f"Permission denied: {path}")
        except Exception as e:
            errors.append(f"Error scanning {path}: {e}")

    scan_directory(dir_path)

    return sorted(valid_files), errors


# Convenience functions

def check_file_readable(file_path: str) -> Tuple[bool, str]:
    """Quick check if file is readable."""
    result = validate_file(file_path, check_content=False)
    return result.is_valid, result.error_message or ""


def check_directory_writable(dir_path: str) -> Tuple[bool, str]:
    """Quick check if directory is writable."""
    result = validate_directory(dir_path, check_writable=True)
    return result.is_valid, result.error_message or ""


def check_image_valid(file_path: str) -> Tuple[bool, str]:
    """Quick check if image is valid."""
    result = validate_image(file_path)
    return result.is_valid, result.error_message or ""


def read_file_with_encoding_fallback(
    file_path: str,
    encodings: List[str] = None
) -> Tuple[Optional[str], str, Optional[str]]:
    """
    Read a text file with automatic encoding detection fallback.

    Args:
        file_path: Path to text file
        encodings: List of encodings to try (default: utf-8, utf-8-sig, latin-1, cp1252)

    Returns:
        Tuple of (content, detected_encoding, error_message)
        - content: File content if successful, None otherwise
        - detected_encoding: The encoding that worked, empty string on failure
        - error_message: Error description if failed, None on success
    """
    if encodings is None:
        encodings = ['utf-8', 'utf-8-sig', 'latin-1', 'cp1252']

    path = Path(file_path)

    if not path.exists():
        return None, '', f"File not found: {file_path}"

    if not path.is_file():
        return None, '', f"Not a file: {file_path}"

    for encoding in encodings:
        try:
            with open(path, 'r', encoding=encoding) as f:
                content = f.read()
            return content, encoding, None
        except UnicodeDecodeError:
            continue
        except PermissionError:
            return None, '', f"Permission denied: {file_path}"
        except Exception as e:
            return None, '', f"Error reading file: {e}"

    return None, '', f"Cannot decode file with encodings: {encodings}"
