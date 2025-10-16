# MongoDB Documentation Pagefind Scripts

This directory contains scripts for building and integrating Pagefind search functionality into MongoDB documentation.

## Files

- `build-pagefind.py` - Main Python script for building Pagefind indexes
- `build-pagefind.sh` - Shell wrapper script for easier execution

## Prerequisites

1. **Node.js and npm** - Required for running Pagefind via npx
2. **Python 3** - Required for running the build script
3. **MongoDB documentation** - HTML files in version directories

## Installation

No installation required! The script uses `npx` which will automatically download Pagefind CLI when needed.

### Dependencies

Python dependencies are managed inline using `uv`'s comment-based dependency injection:
- **beautifulsoup4** - For HTML parsing and manipulation

### Using uv (Recommended)

The script includes inline dependency declarations. Run with `uv` for automatic dependency management:

```bash
# Install uv (if not already installed)
curl -LsSf https://astral.sh/uv/install.sh | sh

# Run the script with automatic dependency management
uv run build-pagefind.py [args]
```

### Using Python directly

You can also run with Python directly, but you'll need to install dependencies manually:

```bash
pip install beautifulsoup4
python3 build-pagefind.py [args]
```

### Verify installation

To verify npx is available:
```bash
npx --version
```

## Usage

### Build indexes for all MongoDB versions
```bash
# Using uv (recommended)
uv run build-pagefind.py

# Using Python directly
python3 build-pagefind.py
```

### Build index for specific version
```bash
# Using uv
uv run build-pagefind.py --version mongodb-v4.2

# Using Python directly
python3 build-pagefind.py --version mongodb-v4.2
```

### Build indexes without UI injection
```bash
# Using uv
uv run build-pagefind.py --skip-ui

# Using Python directly
python3 build-pagefind.py --skip-ui
```

### Using the shell wrapper
```bash
# The shell script automatically detects uv and uses it if available
./build-pagefind.sh
```

## What the script does

1. **Checks Pagefind installation** - Installs via npm if not found
2. **Scans MongoDB versions** - Finds all `mongodb-v*` directories
3. **Builds search indexes** - Creates `_pagefind/` directory in each version
4. **Injects search UI** - Adds Pagefind CSS, JS, and search box to HTML files

## Output

For each MongoDB version, the script creates:
- `_pagefind/` directory with search index files
- Modified HTML files with embedded search functionality
- Search box appears at the top of each page

## Search Features

- **Full-text search** across all HTML content
- **Client-side search** - no server required
- **Fast results** - indexed for quick searching
- **Version-specific** - each MongoDB version has its own search index

## Troubleshooting

### npx not found
```bash
# Install Node.js and npm first
brew install node  # macOS
# or
sudo apt install nodejs npm  # Ubuntu
```

### Permission denied
```bash
chmod +x build-pagefind.sh build-pagefind.py
```

### Python not found
```bash
# Install Python 3
brew install python3  # macOS
# or
sudo apt install python3  # Ubuntu
```

## File Structure After Build

```
mongodb/
├── mongodb-v4.2/
│   ├── _pagefind/          # Search index files
│   │   ├── pagefind.css
│   │   ├── pagefind.js
│   │   └── index files...
│   ├── index.html          # Modified with search UI
│   ├── administration.html # Modified with search UI
│   └── ...                 # All HTML files modified
├── mongodb-v4.0/
│   ├── _pagefind/
│   └── ...
└── scripts/
    ├── build-pagefind.py
    ├── build-pagefind.sh
    └── requirements.txt
```
