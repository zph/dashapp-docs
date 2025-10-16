#!/bin/bash

# Pagefind Build Script for MongoDB Documentation
# This script builds Pagefind search indexes for all MongoDB versions

set -euo pipefail

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Script directory
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
MONGODB_DIR="$(dirname "$SCRIPT_DIR")"
PYTHON_SCRIPT="$SCRIPT_DIR/build-pagefind.py"

echo -e "${BLUE}🔍 MongoDB Documentation Pagefind Builder${NC}"
echo -e "${BLUE}======================================${NC}"

# Check if Python script exists
if [[ ! -f "$PYTHON_SCRIPT" ]]; then
    echo -e "${RED}❌ Python build script not found: $PYTHON_SCRIPT${NC}"
    exit 1
fi

# Check if MongoDB directory exists
if [[ ! -d "$MONGODB_DIR" ]]; then
    echo -e "${RED}❌ MongoDB directory not found: $MONGODB_DIR${NC}"
    exit 1
fi

# Check dependencies
echo -e "${YELLOW}🔍 Checking dependencies...${NC}"

# Check for Node.js/npm (required for npx)
if ! command -v npx &> /dev/null; then
    echo -e "${RED}❌ npx not found. Please install Node.js and npm${NC}"
    echo -e "${YELLOW}   Install with: brew install node (macOS) or apt install nodejs npm (Ubuntu)${NC}"
    exit 1
fi

# Check for Python 3
if ! command -v python3 &> /dev/null; then
    echo -e "${RED}❌ Python 3 not found. Please install Python 3${NC}"
    echo -e "${YELLOW}   Install with: brew install python3 (macOS) or apt install python3 (Ubuntu)${NC}"
    exit 1
fi

# Check for uv (recommended for dependency management)
if command -v uv &> /dev/null; then
    echo -e "${GREEN}✅ uv package manager found${NC}"
    echo -e "${YELLOW}💡 Tip: Use 'uv run build-pagefind.py' for automatic dependency management${NC}"
else
    echo -e "${YELLOW}⚠️  uv not found. Install with: curl -LsSf https://astral.sh/uv/install.sh | sh${NC}"
fi

# Make Python script executable
chmod +x "$PYTHON_SCRIPT"

# Parse command line arguments
SKIP_UI=false
VERSION=""
HELP=false
WORKERS=""
NO_PARALLEL=false

while [[ $# -gt 0 ]]; do
    case $1 in
        --skip-ui)
            SKIP_UI=true
            shift
            ;;
        --version)
            VERSION="$2"
            shift 2
            ;;
        --workers)
            WORKERS="$2"
            shift 2
            ;;
        --no-parallel)
            NO_PARALLEL=true
            shift
            ;;
        --help|-h)
            HELP=true
            shift
            ;;
        *)
            echo -e "${RED}❌ Unknown option: $1${NC}"
            HELP=true
            shift
            ;;
    esac
done

# Show help
if [[ "$HELP" == true ]]; then
    echo "Usage: $0 [OPTIONS]"
    echo ""
    echo "Options:"
    echo "  --skip-ui        Skip UI injection, only build indexes"
    echo "  --version VER    Process specific version (e.g., mongodb-v4.2)"
    echo "  --workers N      Number of parallel workers (default: CPU_COUNT - 3)"
    echo "  --no-parallel    Disable parallel processing, run sequentially"
    echo "  --help, -h       Show this help message"
    echo ""
    echo "Examples:"
    echo "  $0                           # Build indexes for all versions (parallel)"
    echo "  $0 --version mongodb-v4.2    # Build index for MongoDB 4.2 only"
    echo "  $0 --skip-ui                 # Build indexes without UI injection"
    echo "  $0 --workers 4               # Use 4 parallel workers"
    echo "  $0 --no-parallel             # Run sequentially (no parallel processing)"
    exit 0
fi

# Build command
BUILD_CMD="python3 \"$PYTHON_SCRIPT\" --mongodb-dir \"$MONGODB_DIR\""

if [[ "$SKIP_UI" == true ]]; then
    BUILD_CMD="$BUILD_CMD --skip-ui"
fi

if [[ -n "$VERSION" ]]; then
    BUILD_CMD="$BUILD_CMD --version \"$VERSION\""
fi

if [[ -n "$WORKERS" ]]; then
    BUILD_CMD="$BUILD_CMD --workers \"$WORKERS\""
fi

if [[ "$NO_PARALLEL" == true ]]; then
    BUILD_CMD="$BUILD_CMD --no-parallel"
fi

echo -e "${YELLOW}📁 MongoDB directory: $MONGODB_DIR${NC}"
echo -e "${YELLOW}🐍 Python script: $PYTHON_SCRIPT${NC}"

if [[ -n "$VERSION" ]]; then
    echo -e "${YELLOW}🎯 Target version: $VERSION${NC}"
else
    echo -e "${YELLOW}🎯 Target: All versions${NC}"
fi

if [[ "$SKIP_UI" == true ]]; then
    echo -e "${YELLOW}⚠️  UI injection: SKIPPED${NC}"
else
    echo -e "${YELLOW}💉 UI injection: ENABLED${NC}"
fi

if [[ "$NO_PARALLEL" == true ]]; then
    echo -e "${YELLOW}🔄 Processing: SEQUENTIAL${NC}"
elif [[ -n "$WORKERS" ]]; then
    echo -e "${YELLOW}⚡ Workers: $WORKERS${NC}"
else
    echo -e "${YELLOW}⚡ Workers: AUTO (CPU_COUNT - 3)${NC}"
fi

echo ""
echo -e "${BLUE}🚀 Starting Pagefind build process...${NC}"
echo ""

# Execute the build
eval "$BUILD_CMD"

# Check exit code
if [[ $? -eq 0 ]]; then
    echo ""
    echo -e "${GREEN}✅ Pagefind build completed successfully!${NC}"
    echo -e "${GREEN}🔍 Search functionality is now available${NC}"
else
    echo ""
    echo -e "${RED}❌ Pagefind build failed${NC}"
    exit 1
fi
