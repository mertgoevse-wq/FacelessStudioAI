#!/usr/bin/env python
"""
Playwright GitHub Capture Agent für echte Repo Screenshots & Terminal-Aufnahmen als B-Roll.

Features:
- Repo Hero Image (README Banner)
- Code-Snippet Close-ups (main.py, Cargo.toml, go.mod, etc.)
- Terminal Recording (Installation, Demo Run)
- Stars/Forks Counter Animation
"""

import json
import logging
import os
from typing import Any

from playwright.sync_api import sync_playwright

logger = logging.getLogger(__name__)

# Type aliases for Python 3.9+ compatibility
List = list
Dict = dict


def sanitize_repo_name(repo: str) -> str:
    """Konvertiert Repo-Namen in dateisichere Namen."""
    return repo.replace('/', '_').replace('-', '_')


def get_captures_dir(repo: str) -> str:
    """Gibt das Capture-Verzeichnis für ein Repo zurück."""
    safe_name = sanitize_repo_name(repo)
    return f"public/captures/{safe_name}"


def capture_repo(repo: str, headless: bool = True, timeout: int = 60000) -> dict:
    """
    Captured GitHub Repo Screenshots und Terminal-Aufnahmen.

    Args:
        repo: GitHub Repository im Format "owner/name"
        headless: Ob Browser headless laufen soll
        timeout: Timeout in ms für Playwright Operationen

    Returns:
        dict mit Pfaden zu allen generierten Assets
    """
    captures_dir = get_captures_dir(repo)
    os.makedirs(captures_dir, exist_ok=True)

    result: dict[str, Any] = {
        "repo_name": repo,
        "captures_dir": captures_dir,
        "hero_image": str | None,
        "code_snippets": list[dict[str, Any]],
        "terminal_recording": str | None,
    }

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=headless)
        context = browser.new_context(
            viewport={"width": 1920, "height": 1080},
            device_scale_factor=2,
        )
        page = context.new_page()
        page.set_default_timeout(timeout)

        try:
            # 1. Hero Image: README Banner auf Repo-Hauptseite
            print(f"[1/4] Capturing hero image for {repo}...")
            result["hero_image"] = capture_hero_image(page, repo, captures_dir)

            # 2. Code Snippets: Wichtige Dateien
            print(f"[2/4] Capturing code snippets for {repo}...")
            result["code_snippets"] = capture_code_snippets(page, repo, captures_dir)

            # 3. Terminal Recording: Installation/Demo
            print(f"[3/4] Capturing terminal recording for {repo}...")
            result["terminal_recording"] = capture_terminal_recording(page, repo, captures_dir)

            # 4. Stats: Stars/Forks Counter
            print(f"[4/4] Capturing stats for {repo}...")
            capture_stats(page, repo, captures_dir)

        finally:
            browser.close()

    return result


def capture_hero_image(page, repo: str, captures_dir: str) -> str:
    """Captures the README banner/hero area of the repo main page."""
    url = f"https://github.com/{repo}"
    page.goto(url, wait_until="networkidle")

    # Warte auf README Bereich
    try:
        page.wait_for_selector("article.markdown-body, #readme, [data-testid='readme']", timeout=10000)
    except Exception:  # noqa: BLE001
        print("  Warning: README selector timeout")

    # Screenshot vom oberen Bereich (Hero)
    hero_path = os.path.join(captures_dir, "hero.png")

    # Versuche README-Bereich zu screenshoten
    readme_selectors = [
        "article.markdown-body",
        "#readme",
        "[data-testid='readme']",
        ".repository-content",
        "main",
    ]

    screenshot_taken = False
    for selector in readme_selectors:
        try:
            element = page.locator(selector).first
            if element.count() > 0:
                element.screenshot(path=hero_path)
                screenshot_taken = True
                print(f"  Hero captured via selector: {selector}")
                break
        except Exception as e:  # noqa: BLE001
            print(f"  Hero selector {selector} failed: {e}")
            continue

    if not screenshot_taken:
        # Fallback: Ganze Seite oberer Bereich
        page.screenshot(path=hero_path, clip={"x": 0, "y": 0, "width": 1920, "height": 600})
        print("  Hero captured via fallback clip")

    return hero_path


def capture_code_snippets(page, repo: str, captures_dir: str) -> list[dict[str, Any]]:
    """Captures close-up screenshots of important code files."""
    snippets = []

    # Wichtige Dateien die wir suchen (in Prioritätsreihenfolge)
    # Root-level files
    target_files = [
        "README.md",
        "main.py",
        "app.py",
        "cli.py",
        "__main__.py",
        "Cargo.toml",
        "go.mod",
        "package.json",
        "pyproject.toml",
        "setup.py",
        "requirements.txt",
        "Dockerfile",
        "docker-compose.yml",
        ".github/workflows/ci.yml",
    ]


    # Navigiere zu Code-Tab - try main first, then master
    code_url = f"https://github.com/{repo}/tree/main"
    try:
        page.goto(code_url, wait_until="domcontentloaded", timeout=60000)
        page.wait_for_timeout(3000)
    except Exception as e:  # noqa: BLE001
        print(f"  Main branch failed, trying master: {e}")
        # Fallback to master
        code_url = f"https://github.com/{repo}/tree/master"
        page.goto(code_url, wait_until="domcontentloaded", timeout=60000)
        page.wait_for_timeout(3000)

    def capture_file_from_url(file_url: str, display_name: str) -> bool:
        """Helper to capture a single file given its URL."""
        try:
            page.goto(file_url, wait_until="domcontentloaded", timeout=60000)
            page.wait_for_timeout(2000)

            snippet_path = os.path.join(captures_dir, f"snippet_{display_name.replace('/', '_').replace('.', '_')}.png")

            try:
                # Versuche Code-Element zu finden
                code_element = page.locator("table.highlight, .blob-code, [data-testid='file-content'], article.markdown-body").first
                if code_element.count() > 0:
                    code_element.screenshot(path=snippet_path)
                else:
                    # Fallback: Viewport Screenshot
                    page.screenshot(path=snippet_path, clip={"x": 0, "y": 100, "width": 1920, "height": 800})

                snippets.append({
                    "file_name": display_name,
                    "image_path": snippet_path,
                    "url": file_url,
                })
                print(f"  Captured snippet: {display_name}")
                return True
            except Exception as e:  # noqa: BLE001
                print(f"  Failed to capture {display_name}: {e}")
                return False
        except Exception as e:  # noqa: BLE001
            print(f"  Error navigating to {display_name}: {e}")
            return False

    # Finde Datei-Links für Root-level Targets
    for target in target_files:
        try:
            # Suche nach Link zur Datei (try both main and master branches)
            file_link = page.locator(f'a[href*="/blob/main/{target}"], a[href*="/blob/master/{target}"]').first
            if file_link.count() == 0:
                # Versuche case-insensitive
                file_link = page.locator(f'a[href*="{target}"]').first

            if file_link.count() > 0:
                href = file_link.get_attribute("href")
                if href:
                    file_url = f"https://github.com{href}"
                    capture_file_from_url(file_url, target)

        except Exception as e:  # noqa: BLE001
            print(f"  Skipped {target}: {e}")
            continue

    # For monorepos: search for additional files in subdirectories
    # Look for common source directories
    try:
        # Get all directory links from the current tree view
        dir_links = page.locator('a[href*="/tree/"]').all()
        source_dirs = []
        for link in dir_links:
            href = link.get_attribute('href')
            text = link.inner_text().strip()
            if href and 'tree' in href:
                # Convert relative URLs to absolute
                if href.startswith('/'):
                    href = f"https://github.com{href}"
                # Filter for likely source directories
                lower_text = text.lower()
                if any(keyword in lower_text for keyword in ['src', 'lib', 'package', 'core', 'langchain', 'app', 'cli']):
                    source_dirs.append(href)

        # Also check common monorepo paths directly
        common_paths = [
            f"https://github.com/{repo}/tree/master/libs",
            f"https://github.com/{repo}/tree/main/libs",
            f"https://github.com/{repo}/tree/master/packages",
            f"https://github.com/{repo}/tree/main/packages",
            f"https://github.com/{repo}/tree/master/src",
            f"https://github.com/{repo}/tree/main/src",
        ]

        for common_path in common_paths:
            if common_path not in source_dirs:
                source_dirs.append(common_path)

        # For langchain specifically, add known subdirectory paths
        if 'langchain' in repo.lower():
            langchain_paths = [
                f"https://github.com/{repo}/tree/master/libs/langchain",
                f"https://github.com/{repo}/tree/main/libs/langchain",
                f"https://github.com/{repo}/tree/master/libs/langchain/langchain_classic",
                f"https://github.com/{repo}/tree/main/libs/langchain/langchain_classic",
                f"https://github.com/{repo}/tree/master/libs/core",
                f"https://github.com/{repo}/tree/main/libs/core",
            ]
            for p in langchain_paths:
                if p not in source_dirs:
                    source_dirs.append(p)

        # Visit each source directory and look for important files
        important_files = ['pyproject.toml', 'README.md', 'setup.py', 'requirements.txt', 'main.py', 'cli.py', 'app.py', '__main__.py', 'Cargo.toml', 'go.mod', 'package.json']

        # For langchain specifically, also look for Python source files
        if 'langchain' in repo.lower():
            important_files.extend(['__init__.py', 'base_language.py', 'base_memory.py', 'cache.py', 'chains.py', 'agents.py', 'callbacks.py'])

        for src_dir in source_dirs[:10]:  # Limit to 10 directories to avoid too many requests
            try:
                page.goto(src_dir, wait_until="domcontentloaded", timeout=60000)
                page.wait_for_timeout(2000)

                # Look for important files in this directory
                for imp_file in important_files:
                    file_link = page.locator(f'a[href*="/blob/"][href*="{imp_file}"]').first
                    if file_link.count() > 0:
                        href = file_link.get_attribute("href")
                        if href:
                            file_url = f"https://github.com{href}"
                            # Create a display name with the directory path
                            dir_name = src_dir.split('/tree/')[-1].replace('/', '_')
                            display_name = f"{dir_name}/{imp_file}"
                            capture_file_from_url(file_url, display_name)

                # Also try to find Python files in subdirectories (like langchain_classic/)
                if 'langchain' in repo.lower():
                    try:
                        subdirs = page.locator('a[href*="/tree/"]').all()
                        for subdir in subdirs:
                            href = subdir.get_attribute('href')
                            text = subdir.inner_text().strip().lower()
                            if href and 'tree' in href and any(kw in text for kw in ['langchain', 'core', 'chains', 'agents', 'memory', 'callbacks']):
                                # Convert relative URLs to absolute
                                if href.startswith('/'):
                                    href = f"https://github.com{href}"
                                # Navigate to this subdirectory
                                page.goto(href, wait_until="domcontentloaded", timeout=60000)
                                page.wait_for_timeout(1500)

                                # Look for .py files
                                py_files = page.locator('a[href*="/blob/"][href$=".py"]').all()
                                for py_file in py_files[:5]:  # Limit to 5 Python files per subdir
                                    py_href = py_file.get_attribute('href')
                                    py_text = py_file.inner_text().strip()
                                    if py_href and py_text:
                                        file_url = f"https://github.com{py_href}"
                                        subdir_name = href.split('/tree/')[-1].replace('/', '_')
                                        display_name = f"{subdir_name}/{py_text}"
                                        capture_file_from_url(file_url, display_name)
                    except Exception as e:  # noqa: BLE001
                        print(f"  Error exploring subdirectories of {src_dir}: {e}")

            except Exception as e:  # noqa: BLE001
                print(f"  Skipped directory {src_dir}: {e}")
                continue

    except Exception as e:  # noqa: BLE001
        print(f"  Error exploring monorepo structure: {e}")

    # Generate snippets manifest for Remotion integration (always create, even if empty)
    snippets_manifest = {
        "snippets": [
            {
                "file_name": s["file_name"],
                "image_path": os.path.basename(s["image_path"]),  # Just filename for staticFile()
                "url": s["url"]
            }
            for s in snippets
        ]
    }
    manifest_path = os.path.join(captures_dir, "snippets.json")
    with open(manifest_path, 'w') as f:
        json.dump(snippets_manifest, f, indent=2)
    print(f"  Generated snippets manifest: {manifest_path} ({len(snippets)} snippets)")

    return snippets


def capture_terminal_recording(page, repo: str, captures_dir: str) -> str:
    """
    Captures a terminal-like recording of installation/demo.
    Da GitHub keine echte Terminal-Aufnahme hat, simulieren wir es
    durch Screenshots der Installations-Anweisungen im README.
    """
    recording_path = os.path.join(captures_dir, "terminal.webm")

    # Gehe zurück zur Hauptseite für Installations-Section
    url = f"https://github.com/{repo}"
    page.goto(url, wait_until="networkidle")

    # Suche nach Installations-Sektion im README
    install_keywords = ["install", "installation", "getting started", "quickstart", "usage", "example"]
    install_section = None

    for keyword in install_keywords:
        try:
            # Suche nach Header mit Installations-Keywords
            header = page.locator(f"h1:has-text('{keyword}'), h2:has-text('{keyword}'), h3:has-text('{keyword}')").first
            if header.count() > 0:
                install_section = header
                break
        except Exception as e:  # noqa: BLE001
            logger.debug(f"Keyword '{keyword}' search failed: {e}")
            continue

    if install_section:
        # Scrolle zu Installations-Sektion
        install_section.scroll_into_view_if_needed()
        page.wait_for_timeout(500)

        # Nehme Screenshots der Installations-Befehle
        # Wir simulieren ein "Video" durch mehrere Screenshots
        frames = []
        code_blocks = page.locator("pre code, .highlight").all()

        for i, block in enumerate(code_blocks[:5]):  # Max 5 Code-Blöcke
            try:
                frame_path = os.path.join(captures_dir, f"terminal_frame_{i}.png")
                block.screenshot(path=frame_path)
                frames.append(frame_path)
            except Exception as e:  # noqa: BLE001
                logger.debug(f"Code block screenshot {i} failed: {e}")

        # Erstelle ein einfaches WebM aus Frames (via FFmpeg falls verfügbar)
        if frames:
            create_webm_from_frames(frames, recording_path, duration_per_frame=2.0)
            print(f"  Created terminal recording with {len(frames)} frames")
        else:
            # Fallback: Screenshot der Installations-Sektion
            page.screenshot(path=recording_path.replace('.webm', '.png'), clip={"x": 0, "y": 200, "width": 1920, "height": 600})
            recording_path = recording_path.replace('.webm', '.png')
            print("  Fallback: static terminal screenshot")
    else:
        # Fallback: Ganze README als "Terminal"
        page.screenshot(path=recording_path.replace('.webm', '.png'), clip={"x": 0, "y": 200, "width": 1920, "height": 600})
        recording_path = recording_path.replace('.webm', '.png')
        print("  No install section found, using fallback")

    return recording_path


def create_webm_from_frames(frame_paths: List[str], output_path: str, duration_per_frame: float = 2.0) -> bool:
    """Erstellt ein WebM Video aus PNG Frames via FFmpeg."""
    try:
        import subprocess

        # Erstelle concat file für FFmpeg
        concat_file = os.path.join(os.path.dirname(output_path), "frames.txt")
        with open(concat_file, 'w') as f:
            for frame in frame_paths:
                f.write(f"file '{os.path.abspath(frame)}'\n")
                f.write(f"duration {duration_per_frame}\n")
            # Letzter Frame ohne duration
            f.write(f"file '{os.path.abspath(frame_paths[-1])}'\n")

        # FFmpeg Befehl
        cmd = [
            "ffmpeg", "-y",
            "-f", "concat",
            "-safe", "0",
            "-i", concat_file,
            "-c:v", "libvpx-vp9",
            "-pix_fmt", "yuva420p",
            "-b:v", "2M",
            output_path
        ]

        result = subprocess.run(cmd, capture_output=True, text=True, timeout=60, check=False)
        if result.returncode == 0:
            print(f"  WebM created: {output_path}")
            # Cleanup
            os.unlink(concat_file)
            return True
        else:
            print(f"  FFmpeg error: {result.stderr}")
            return False
    except Exception as e:  # noqa: BLE001
        print(f"  WebM creation failed: {e}")
        return False


def capture_stats(page, repo: str, captures_dir: str) -> Dict:
    """Captures Stars/Forks/Watchers counts for animation."""
    url = f"https://github.com/{repo}"
    page.goto(url, wait_until="networkidle")

    stats = {}

    # Stars
    try:
        stars_elem = page.locator('a[href$="/stargazers"] strong, #repo-stars-counter-star, [data-testid="stargazers-count"]').first
        if stars_elem.count() > 0:
            stats["stars"] = stars_elem.inner_text().strip()
    except Exception as e:  # noqa: BLE001
        logger.debug(f"Stars capture failed: {e}")

    # Forks
    try:
        forks_elem = page.locator('a[href$="/forks"] strong, #repo-forks-counter, [data-testid="forks-count"]').first
        if forks_elem.count() > 0:
            stats["forks"] = forks_elem.inner_text().strip()
    except Exception as e:  # noqa: BLE001
        logger.debug(f"Forks capture failed: {e}")

    # Watchers
    try:
        watchers_elem = page.locator('a[href$="/watchers"] strong, [data-testid="watchers-count"]').first
        if watchers_elem.count() > 0:
            stats["watchers"] = watchers_elem.inner_text().strip()
    except Exception as e:  # noqa: BLE001
        logger.debug(f"Watchers capture failed: {e}")

    # Speichere Stats als JSON
    stats_path = os.path.join(captures_dir, "stats.json")
    with open(stats_path, 'w') as f:
        json.dump(stats, f, indent=2)

    print(f"  Stats captured: {stats}")
    return stats


def capture_all_repos(repos: List[str], headless: bool = True) -> List[Dict]:
    """Captures multiple repositories sequentially."""
    results = []
    for repo in repos:
        print(f"\n{'='*50}")
        print(f"Capturing: {repo}")
        print(f"{'='*50}")
        try:
            result = capture_repo(repo, headless=headless)
            results.append(result)
        except Exception as e:  # noqa: BLE001
            print(f"❌ Failed to capture {repo}: {e}")
            results.append({
                "repo_name": repo,
                "error": str(e),
            })
    return results


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Playwright GitHub Capture Agent")
    parser.add_argument("repos", nargs="*", help="Repositories to capture (owner/name)")
    parser.add_argument("--file", "-f", help="JSON file with repo list")
    parser.add_argument("--headless", action="store_true", default=True, help="Run headless")
    parser.add_argument("--no-headless", action="store_false", dest="headless", help="Run with visible browser")

    args = parser.parse_args()

    repos = args.repos
    if args.file:
        with open(args.file, 'r') as f:
            data = json.load(f)
            if isinstance(data, list):
                repos = [item.get("name", item) if isinstance(item, dict) else item for item in data]

    if not repos:
        # Default: aus public/repos.json lesen
        default_repos_file = "public/repos.json"
        if os.path.exists(default_repos_file):
            with open(default_repos_file, 'r') as f:
                data = json.load(f)
                repos = [item["name"] for item in data]
        else:
            repos = ["langchain-ai/langchain", "ollama/ollama"]

    print(f"Capturing {len(repos)} repositories...")
    results = capture_all_repos(repos, headless=args.headless)

    # Summary
    print(f"\n{'='*50}")
    print("CAPTURE SUMMARY")
    print(f"{'='*50}")
    for result in results:
        if "error" in result:
            print(f"[FAIL] {result['repo_name']}: {result['error']}")
        else:
            print(f"[OK] {result['repo_name']}: {len(result.get('code_snippets', []))} snippets, hero: {result.get('hero_image') is not None}, terminal: {result.get('terminal_recording') is not None}")

    # Save results
    with open("output/capture_results.json", "w") as f:
        json.dump(results, f, indent=2)
    print("\nResults saved to output/capture_results.json")