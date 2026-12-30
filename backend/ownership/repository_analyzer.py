
import io
import re
import json
import urllib.request
import urllib.error
import zipfile
from pathlib import Path
from urllib.parse import urlparse, unquote


# --------------------------------------------------
# CONFIGURATION
# --------------------------------------------------

MAX_FILES = 100
MAX_FILE_SIZE = 200_000
MAX_TOTAL_CONTENT = 120_000
MAX_ARCHIVE_SIZE = 25 * 1024 * 1024

ALLOWED_EXTENSIONS = {
    ".py", ".js", ".jsx", ".ts", ".tsx",
    ".java", ".c", ".cpp", ".h", ".hpp",
    ".html", ".css", ".scss",
    ".json", ".yaml", ".yml", ".toml",
    ".sql", ".md", ".txt", ".sh",
    ".go", ".rs", ".php", ".rb",
    ".vue", ".svelte"
}

IGNORED_PARTS = {
    ".git", "node_modules", "__pycache__",
    ".venv", "venv", "env",
    "dist", "build", ".next",
    ".idea", ".vscode", "coverage",
    "site-packages", "vendor"
}

IGNORED_FILES = {
    ".env", ".env.local", ".env.production",
    "id_rsa", "id_ed25519",
    "credentials.json", "secrets.json",
    "service-account.json"
}


# --------------------------------------------------
# GITHUB URL VALIDATION
# --------------------------------------------------

def parse_github_url(github_url: str):
    """
    Extract owner and repository name from a GitHub URL.
    Supports standard repository URLs.
    """

    if not github_url or not isinstance(github_url, str):
        raise ValueError("GitHub repository URL is required.")

    parsed = urlparse(github_url.strip())

    if parsed.scheme not in {"http", "https"}:
        raise ValueError("Invalid GitHub URL.")

    if parsed.netloc.lower() not in {"github.com", "www.github.com"}:
        raise ValueError("Only GitHub repository URLs are supported.")

    parts = [unquote(part) for part in parsed.path.strip("/").split("/")]

    if len(parts) < 2:
        raise ValueError("Invalid GitHub repository URL.")

    owner = parts[0]
    repository = parts[1].removesuffix(".git")

    if not owner or not repository:
        raise ValueError("GitHub owner or repository name is missing.")

    if not re.fullmatch(r"[A-Za-z0-9_.-]+", owner):
        raise ValueError("Invalid GitHub owner name.")

    if not re.fullmatch(r"[A-Za-z0-9_.-]+", repository):
        raise ValueError("Invalid repository name.")

    return owner, repository


# --------------------------------------------------
# DOWNLOAD PUBLIC GITHUB REPOSITORY
# --------------------------------------------------

def download_github_repository(github_url: str):
    """
    Download a public GitHub repository as a ZIP archive.
    """

    owner, repository = parse_github_url(github_url)

    api_url = (
        f"https://api.github.com/repos/{owner}/{repository}"
    )

    request = urllib.request.Request(
        api_url,
        headers={
            "Accept": "application/vnd.github+json",
            "User-Agent": "PersonaDNA-Ownership-Verification"
        }
    )

    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            metadata = json.loads(response.read().decode("utf-8"))

    except urllib.error.HTTPError as error:
        if error.code == 404:
            raise ValueError(
                "Repository not found or repository is private."
            )
        raise ValueError(
            f"GitHub request failed with status {error.code}."
        )

    except urllib.error.URLError:
        raise ValueError("Unable to connect to GitHub.")

    default_branch = metadata.get("default_branch")

    if not default_branch:
        raise ValueError("Could not identify the repository branch.")

    archive_url = (
        f"https://codeload.github.com/"
        f"{owner}/{repository}/zip/refs/heads/{default_branch}"
    )

    request = urllib.request.Request(
        archive_url,
        headers={"User-Agent": "PersonaDNA-Ownership-Verification"}
    )

    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            archive_data = response.read(MAX_ARCHIVE_SIZE + 1)

    except urllib.error.HTTPError as error:
        raise ValueError(
            f"Could not download repository: HTTP {error.code}."
        )

    except urllib.error.URLError:
        raise ValueError("Repository download failed.")

    if len(archive_data) > MAX_ARCHIVE_SIZE:
        raise ValueError("Repository ZIP exceeds the 25 MB limit.")

    return archive_data, {
        "owner": owner,
        "repository": repository,
        "default_branch": default_branch,
        "source": "github"
    }


# --------------------------------------------------
# FILE FILTERING
# --------------------------------------------------

def should_ignore_file(file_path: str):
    path = Path(file_path)

    if path.name.lower() in IGNORED_FILES:
        return True

    if path.suffix.lower() not in ALLOWED_EXTENSIONS:
        return True

    if any(part.lower() in IGNORED_PARTS for part in path.parts):
        return True

    if path.name.startswith("."):
        return True

    return False


# --------------------------------------------------
# READ PROJECT ZIP
# --------------------------------------------------

def analyze_zip_archive(archive_data: bytes):
    """
    Read source files from a ZIP archive safely.
    Does not extract files onto the computer.
    """

    if not archive_data:
        raise ValueError("ZIP file is empty.")

    if len(archive_data) > MAX_ARCHIVE_SIZE:
        raise ValueError("ZIP file exceeds the 25 MB limit.")

    try:
        archive = zipfile.ZipFile(io.BytesIO(archive_data))
    except zipfile.BadZipFile:
        raise ValueError("The uploaded file is not a valid ZIP archive.")

    project_files = {}
    total_content = 0

    with archive:
        for info in archive.infolist():

            if info.is_dir():
                continue

            file_path = info.filename.replace("\\", "/")
            path = Path(file_path)

            # Prevent ZIP path traversal.
            if path.is_absolute() or ".." in path.parts:
                continue

            if should_ignore_file(file_path):
                continue

            if info.file_size > MAX_FILE_SIZE:
                continue

            if len(project_files) >= MAX_FILES:
                break

            if total_content >= MAX_TOTAL_CONTENT:
                break

            try:
                raw_content = archive.read(info)

                content = raw_content.decode("utf-8")

            except (UnicodeDecodeError, RuntimeError, OSError):
                continue

            remaining = MAX_TOTAL_CONTENT - total_content

            if len(content) > remaining:
                content = content[:remaining]

            if not content.strip():
                continue

            project_files[file_path] = content
            total_content += len(content)

    if not project_files:
        raise ValueError(
            "No supported source-code files were found in the repository."
        )

    return project_files


# --------------------------------------------------
# PROJECT ANALYSIS
# --------------------------------------------------

def build_project_summary(project_files: dict):
    """
    Prepare a basic structural summary of the project.
    """

    extensions = {}
    file_names = []

    for file_path in project_files:
        extension = Path(file_path).suffix.lower()

        extensions[extension] = extensions.get(extension, 0) + 1
        file_names.append(file_path)

    return {
        "total_files": len(project_files),
        "file_names": file_names,
        "languages": extensions
    }


# --------------------------------------------------
# MAIN REPOSITORY ANALYZER
# --------------------------------------------------

def analyze_repository(
    github_url: str = None,
    zip_path: str = None
):
    """
    Analyze a project supplied through either:
    1. A public GitHub repository URL
    2. A locally uploaded ZIP file

    Returns source-code evidence for question generation.
    """

    if bool(github_url) == bool(zip_path):
        raise ValueError(
            "Provide exactly one source: GitHub URL or ZIP file."
        )

    if github_url:

        archive_data, metadata = download_github_repository(
            github_url
        )

    else:

        zip_file = Path(zip_path)

        if not zip_file.exists() or not zip_file.is_file():
            raise ValueError("Uploaded ZIP file could not be found.")

        if zip_file.suffix.lower() != ".zip":
            raise ValueError("Only ZIP files are supported.")

        if zip_file.stat().st_size > MAX_ARCHIVE_SIZE:
            raise ValueError("ZIP file exceeds the 25 MB limit.")

        archive_data = zip_file.read_bytes()

        metadata = {
            "source": "zip",
            "repository": zip_file.stem
        }

    project_files = analyze_zip_archive(archive_data)

    summary = build_project_summary(project_files)

    return {
        "success": True,
        "metadata": metadata,
        "summary": summary,
        "project_files": project_files
    }
