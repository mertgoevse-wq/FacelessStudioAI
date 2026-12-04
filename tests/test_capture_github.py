#!/usr/bin/env python
"""
Tests für scripts/capture_github.py - Playwright GitHub Capture Agent
"""

import os
import sys
from pathlib import Path

# Add scripts to path
sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))

import pytest

pytestmark = pytest.mark.network


def test_capture_module_exists():
    """Test dass das capture_github Modul existiert und importiert werden kann."""
    import capture_github
    assert hasattr(capture_github, 'capture_repo')


def test_capture_repo_returns_expected_structure():
    """Test dass capture_repo die erwartete Struktur zurückgibt."""
    import capture_github

    # Test mit einem bekannten Repo
    result = capture_github.capture_repo("langchain-ai/langchain", headless=True)

    # Prüfe Struktur
    assert isinstance(result, dict), "Result should be a dict"
    assert 'repo_name' in result, "Must have repo_name"
    assert 'captures_dir' in result, "Must have captures_dir"
    assert 'hero_image' in result, "Must have hero_image"
    assert 'code_snippets' in result, "Must have code_snippets"
    assert 'terminal_recording' in result, "Must have terminal_recording"

    assert result['repo_name'] == "langchain-ai/langchain"
    assert os.path.exists(result['captures_dir']), "Captures directory should exist"


def test_capture_repo_creates_hero_image():
    """Test dass ein Hero Image (README Banner) erstellt wird."""
    import capture_github

    result = capture_github.capture_repo("langchain-ai/langchain", headless=True)

    hero = result['hero_image']
    assert hero is not None, "Hero image should not be None"
    assert os.path.exists(hero), f"Hero image file should exist: {hero}"
    assert hero.endswith('.png'), "Hero image should be PNG"


def test_capture_repo_creates_code_snippets():
    """Test dass Code-Snippet Close-ups erstellt werden (falls verfügbar)."""
    import capture_github

    result = capture_github.capture_repo("langchain-ai/langchain", headless=True)

    snippets = result['code_snippets']
    assert isinstance(snippets, list), "Code snippets should be a list"
    # Code snippets sind optional - GitHub Repos haben nicht immer die gesuchten Dateien
    # Wenn vorhanden, prüfe Struktur
    for snippet in snippets:
        assert 'file_name' in snippet, "Snippet must have file_name"
        assert 'image_path' in snippet, "Snippet must have image_path"
        assert os.path.exists(snippet['image_path']), f"Snippet image should exist: {snippet['image_path']}"
        assert snippet['image_path'].endswith('.png'), "Snippet should be PNG"


def test_capture_repo_creates_terminal_recording():
    """Test dass Terminal Recording erstellt wird."""
    import capture_github

    result = capture_github.capture_repo("langchain-ai/langchain", headless=True)

    terminal = result['terminal_recording']
    assert terminal is not None, "Terminal recording should not be None"
    assert os.path.exists(terminal), f"Terminal recording should exist: {terminal}"
    # WebM für Video
    assert terminal.endswith('.webm'), "Terminal recording should be WebM"


def test_capture_repo_output_structure_in_public():
    """Test dass Outputs im public/captures/ Verzeichnis landen."""
    import capture_github

    result = capture_github.capture_repo("langchain-ai/langchain", headless=True)

    captures_dir = result['captures_dir']
    assert 'public/captures' in captures_dir, "Should be in public/captures/"
    # sanitize_repo_name ersetzt / und - mit _
    assert 'langchain_ai_langchain' in captures_dir


def test_capture_multiple_repos():
    """Test dass mehrere Repos nacheinander gecaptured werden können."""
    import capture_github

    repos = ["langchain-ai/langchain", "ollama/ollama"]
    results = []

    for repo in repos:
        result = capture_github.capture_repo(repo, headless=True)
        results.append(result)

    assert len(results) == 2
    for result in results:
        assert 'captures_dir' in result
        assert os.path.exists(result['captures_dir'])


if __name__ == "__main__":
    pytest.main([__file__, "-v", "-s"])