#!/usr/bin/env -S uv run
# /// script
# dependencies = [
#     "beautifulsoup4>=4.12.0",
# ]
# ///
"""
Pagefind Build Script for MongoDB Documentation

This script builds Pagefind search indexes for each MongoDB version directory.
It installs Pagefind CLI if needed and creates search indexes for all HTML files.

Dependencies are automatically managed by uv when running with:
    uv run build-pagefind.py [args]
"""

import os
import sys
import subprocess
import shutil
from pathlib import Path
import argparse
import json
import multiprocessing
from concurrent.futures import ProcessPoolExecutor, as_completed
import time
from bs4 import BeautifulSoup

def get_optimal_workers():
    """Calculate optimal number of worker processes (CORE_COUNT - 3)."""
    core_count = multiprocessing.cpu_count()
    workers = max(1, core_count - 3)  # Ensure at least 1 worker
    print(f"🖥️  CPU cores: {core_count}, Using {workers} parallel workers")
    return workers

def check_pagefind_available():
    """Check if Pagefind CLI is available via npx."""
    try:
        result = subprocess.run(['npx', 'pagefind', '--version'],
                              capture_output=True, text=True, check=True)
        print(f"✅ Pagefind is available via npx: {result.stdout.strip()}")
        return True
    except (subprocess.CalledProcessError, FileNotFoundError):
        print("❌ Pagefind CLI not available via npx")
        print("This will be downloaded automatically on first use")
        return True  # npx will download it automatically

def get_mongodb_versions(mongodb_dir):
    """Get list of MongoDB version directories."""
    versions = []
    for item in os.listdir(mongodb_dir):
        item_path = os.path.join(mongodb_dir, item)
        if os.path.isdir(item_path) and item.startswith('mongodb-v'):
            versions.append(item)
    return sorted(versions)

def build_pagefind_index_worker(args):
    """Worker function for building Pagefind index (for parallel processing)."""
    version_dir, version_name, mongodb_base_dir = args

    # Change to version directory
    original_dir = os.getcwd()
    os.chdir(version_dir)

    try:
        # Run pagefind via npx to build index
        cmd = ['npx', 'pagefind', '--site', '.', '--output-subdir', 'pagefind']

        result = subprocess.run(cmd, capture_output=True, text=True, check=True)

        # Check if _pagefind directory was created
        pagefind_dir = Path('pagefind')
        files_count = 0
        if pagefind_dir.exists():
            files_count = len(list(pagefind_dir.rglob('*')))

        return {
            'version': version_name,
            'success': True,
            'files_count': files_count,
            'output': result.stdout
        }

    except subprocess.CalledProcessError as e:
        return {
            'version': version_name,
            'success': False,
            'error': str(e),
            'stderr': e.stderr
        }
    finally:
        # Return to original directory
        os.chdir(original_dir)

def build_pagefind_index(version_dir, version_name):
    """Build Pagefind index for a specific MongoDB version (legacy function)."""
    print(f"\n🔍 Building Pagefind index for {version_name}...")

    # Change to version directory
    os.chdir(version_dir)

    try:
        # Run pagefind via npx to build index
        cmd = ['npx', 'pagefind', '--site', '.', '--output-subdir', 'pagefind']
        print(f"Running: {' '.join(cmd)}")

        result = subprocess.run(cmd, capture_output=True, text=True, check=True)
        print(f"✅ Pagefind index built successfully for {version_name}")

        # Check if _pagefind directory was created
        pagefind_dir = Path('pagefind')
        if pagefind_dir.exists():
            files_count = len(list(pagefind_dir.rglob('*')))
            print(f"   Created {files_count} files in pagefind directory")
        else:
            print(f"⚠️  Warning: pagefind directory not found for {version_name}")

        return True

    except subprocess.CalledProcessError as e:
        print(f"❌ Failed to build Pagefind index for {version_name}: {e}")
        print(f"   Error output: {e.stderr}")
        return False
    finally:
        # Return to original directory
        os.chdir('..')

def process_html_file(args):
    """Process a single HTML file with BeautifulSoup."""
    html_file, pagefind_css, pagefind_js, pagefind_search_html = args

    try:
        with open(html_file, 'r', encoding='utf-8') as f:
            content = f.read()

        # Skip if already processed with correct files
        if '/pagefind/pagefind-ui.css' in content and '/pagefind/pagefind-ui.js' in content:
            return False  # No processing needed

        # Parse HTML and remove problematic JavaScript imports
        soup = BeautifulSoup(content, 'html.parser')

        # Remove problematic script tags
        scripts_to_remove = []
        for script in soup.find_all('script'):
            script_content = script.get_text().lower() if script.get_text() else ''
            script_src = script.get('src', '').lower() if script.get('src') else ''

            # Conservative list of advertising and tracking keywords
            ad_tracking_keywords = [
                'googletag', 'gptadslots', 'googletagservices', 'gtag',
                'googletagmanager', 'doubleclick', 'google-analytics', 'googleadservices',
                'googlesyndication', 'gtm', 'google-tag-manager',
                'adnxs', 'amazon-adsystem', 'adsystem', 'adsense', 'adwords',
                'facebook.net', 'googlesyndication',
                'tracking', 'pixel', 'beacon', 'hotjar', 'mixpanel', 'segment',
                'amplitude', 'heap', 'fullstory', 'logrocket', 'sentry',
                'bugsnag', 'rollbar', 'datadog',
                'marketo', 'hubspot', 'pardot', 'eloqua', 'salesforce',
                'mailchimp', 'constant-contact', 'aweber', 'getresponse',
                'crazyegg', 'optimizely', 'vwo', 'unbounce', 'intercom',
                'zendesk', 'freshdesk', 'helpscout', 'drift', 'olark'
            ]

            # Remove advertising and tracking scripts
            if any(keyword in script_content or keyword in script_src for keyword in ad_tracking_keywords):
                scripts_to_remove.append(script)
            elif any(keyword in script_src for keyword in ['jquery', 'bootstrap', 'underscore', 'controller.js']):
                scripts_to_remove.append(script)
            elif 'pagefind' in script_content or 'pagefind' in script_src:
                scripts_to_remove.append(script)

        # Remove identified scripts
        for script in scripts_to_remove:
            script.decompose()

        # Remove problematic noscript tags
        for noscript in soup.find_all('noscript'):
            noscript_content = noscript.get_text().lower()
            noscript_keywords = [
                'google tag manager', 'gtm', 'googletagmanager', 'doubleclick',
                'facebook.net', 'googlesyndication', 'tracking', 'pixel', 'beacon'
            ]
            if any(keyword in noscript_content for keyword in noscript_keywords):
                noscript.decompose()

        # Remove old Pagefind link tags
        for link in soup.find_all('link'):
            if link.get('href') and 'pagefind' in link.get('href', '').lower():
                link.decompose()

        # Remove advertising iframes
        for iframe in soup.find_all('iframe'):
            iframe_src = iframe.get('src', '').lower() if iframe.get('src') else ''
            iframe_keywords = ['doubleclick', 'googlesyndication', 'googleadservices', 'facebook.net']
            if any(keyword in iframe_src for keyword in iframe_keywords):
                iframe.decompose()

        # Remove advertising meta tags
        for meta in soup.find_all('meta'):
            meta_content = meta.get('content', '').lower() if meta.get('content') else ''
            meta_name = meta.get('name', '').lower() if meta.get('name') else ''
            meta_property = meta.get('property', '').lower() if meta.get('property') else ''
            meta_keywords = ['google-site-verification', 'facebook-domain-verification', 'googletagmanager', 'gtm']
            if any(keyword in meta_content or keyword in meta_name or keyword in meta_property for keyword in meta_keywords):
                meta.decompose()

        # Convert back to string
        content = str(soup)

        # Re-parse HTML for injection
        soup = BeautifulSoup(content, 'html.parser')

        # Inject Pagefind CSS in head
        head = soup.find('head')
        if head and not soup.find('link', href='/pagefind/pagefind-ui.css'):
            css_link = BeautifulSoup(pagefind_css.strip(), 'html.parser')
            head.insert(0, css_link)

        # Inject search div and JavaScript in body
        body = soup.find('body')
        if body:
            if not soup.find('div', id='search'):
                search_div = BeautifulSoup(pagefind_search_html.strip(), 'html.parser')
                body.insert(0, search_div)
            if not soup.find('script', src='/pagefind/pagefind-ui.js'):
                js_script = BeautifulSoup(pagefind_js.strip(), 'html.parser')
                body.append(js_script)

        # Write modified content back
        with open(html_file, 'w', encoding='utf-8') as f:
            f.write(str(soup))

        return True  # Successfully processed

    except Exception as e:
        print(f'⚠️  Warning: Failed to process {html_file}: {e}')
        return False

def inject_pagefind_ui(version_dir, version_name, workers=None):
    """Inject Pagefind search UI into HTML files."""
    print(f"\n💉 Injecting Pagefind UI into {version_name} HTML files...")

    # Pagefind UI injection code
    pagefind_css = """
    <link href="/pagefind/pagefind-ui.css" rel="stylesheet">
    """

    pagefind_js = """
    <script src="/pagefind/pagefind-ui.js"></script>
    <script>
        window.addEventListener('DOMContentLoaded', (event) => {
            new PagefindUI({ element: "#search", showSubResults: true });
        });
    </script>
    """

    pagefind_search_html = """
    <div id="search"></div>
    """

    # Find all HTML files
    html_files = list(Path(version_dir).rglob('*.html'))

    if not html_files:
        return 0

    # Prepare arguments for parallel processing
    args_list = [(html_file, pagefind_css, pagefind_js, pagefind_search_html)
                 for html_file in html_files]

    # Use parallel processing if workers specified, otherwise sequential
    if workers and workers > 1:
        print(f'🔄 Processing {len(html_files)} HTML files with {workers} workers...')

        with ProcessPoolExecutor(max_workers=workers) as executor:
            results = list(executor.map(process_html_file, args_list))

        html_files_processed = sum(results)
    else:
        print(f'🔄 Processing {len(html_files)} HTML files sequentially...')
        html_files_processed = sum(process_html_file(args) for args in args_list)

    print(f"✅ Processed {html_files_processed} HTML files for {version_name}")
    return html_files_processed

def main():
    parser = argparse.ArgumentParser(description='Build Pagefind indexes for MongoDB documentation')
    parser.add_argument('--mongodb-dir', default='mongodb',
                       help='Path to MongoDB documentation directory')
    parser.add_argument('--version', help='Specific version to process (e.g., mongodb-v4.2)')
    parser.add_argument('--skip-ui', action='store_true',
                       help='Skip UI injection, only build indexes')
    parser.add_argument('--workers', type=int, default=None,
                       help='Number of parallel workers (default: CPU_COUNT - 3)')
    parser.add_argument('--no-parallel', action='store_true',
                       help='Disable parallel processing, run sequentially')

    args = parser.parse_args()

    mongodb_dir = Path(args.mongodb_dir)
    if not mongodb_dir.exists():
        print(f"❌ MongoDB directory not found: {mongodb_dir}")
        sys.exit(1)

    # Check if Pagefind is available via npx
    if not check_pagefind_available():
        sys.exit(1)

    # Get versions to process
    if args.version:
        versions = [args.version] if (mongodb_dir / args.version).exists() else []
        if not versions:
            print(f"❌ Version directory not found: {args.version}")
            sys.exit(1)
    else:
        versions = get_mongodb_versions(mongodb_dir)

    if not versions:
        print("❌ No MongoDB version directories found")
        sys.exit(1)

    print(f"📚 Found {len(versions)} MongoDB versions to process")

    # Process versions in parallel
    successful_builds = 0
    total_html_files = 0

    original_dir = os.getcwd()

    try:
        # Prepare arguments for parallel processing
        worker_args = []
        for version in versions:
            version_path = mongodb_dir / version
            version_name = version.replace('mongodb-v', 'MongoDB ')
            worker_args.append((str(version_path), version_name, str(mongodb_dir)))

        # Determine processing mode
        workers = args.workers if args.workers else get_optimal_workers()

        if args.no_parallel or len(versions) == 1:
            # Sequential processing
            print(f"\n🔄 Processing versions sequentially...")
            start_time = time.time()

            for version in versions:
                version_path = mongodb_dir / version
                version_name = version.replace('mongodb-v', 'MongoDB ')

                print(f"\n{'='*60}")
                print(f"Processing {version_name}")
                print(f"{'='*60}")

                # Build Pagefind index
                if build_pagefind_index(version_path, version_name):
                    successful_builds += 1

                    # Inject UI if not skipped
                    if not args.skip_ui:
                        html_count = inject_pagefind_ui(version_path, version_name, workers)
                        total_html_files += html_count

            end_time = time.time()
            print(f"\n⏱️  Sequential build completed in {end_time - start_time:.1f} seconds")

        else:
            # Parallel processing
            max_workers = args.workers if args.workers else get_optimal_workers()

            print(f"\n🚀 Starting parallel build with {max_workers} workers...")
            start_time = time.time()

            # Process versions in parallel
            with ProcessPoolExecutor(max_workers=max_workers) as executor:
                # Submit all jobs
                future_to_version = {
                    executor.submit(build_pagefind_index_worker, args): args[1]
                    for args in worker_args
                }

                # Process completed jobs
                for future in as_completed(future_to_version):
                    version_name = future_to_version[future]
                    try:
                        result = future.result()

                        if result['success']:
                            print(f"✅ {result['version']}: Built index with {result['files_count']} files")
                            successful_builds += 1

                            # Inject UI if not skipped
                            if not args.skip_ui:
                                version_path = mongodb_dir / result['version'].replace('MongoDB ', 'mongodb-v')
                                html_count = inject_pagefind_ui(version_path, result['version'], workers)
                                total_html_files += html_count
                        else:
                            print(f"❌ {result['version']}: Failed - {result['error']}")

                    except Exception as e:
                        print(f"❌ {version_name}: Exception - {e}")

            end_time = time.time()
            print(f"\n⏱️  Parallel build completed in {end_time - start_time:.1f} seconds")

    finally:
        os.chdir(original_dir)

    # Summary
    print(f"\n{'='*60}")
    print("📊 BUILD SUMMARY")
    print(f"{'='*60}")
    print(f"✅ Successfully built indexes for: {successful_builds}/{len(versions)} versions")
    if not args.skip_ui:
        print(f"💉 Processed HTML files: {total_html_files}")
    print(f"🔍 Search functionality ready for {successful_builds} MongoDB versions")

if __name__ == '__main__':
    main()
