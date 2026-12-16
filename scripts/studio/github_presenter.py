"""Public GitHub data and the local, reusable Sascha presenter."""

from __future__ import annotations

import io
import re
import subprocess
from collections.abc import Collection
from html.parser import HTMLParser
from pathlib import Path
from tempfile import TemporaryDirectory

import httpx
import numpy as np
from app_paths import resource_root
from PIL import Image, ImageDraw, ImageFilter
from studio.film_qc import copy_findings

HOST_VOICE = "piper:de_DE-thorsten-medium"
HOST_EN_VOICE = "piper:en_GB-alan-medium"
HOST_SIZE = (480, 360)
SLUG = r"[A-Za-z0-9][A-Za-z0-9-]{0,38}/[A-Za-z0-9_.-]{1,100}"
GITHUB_URL = re.compile(
    rf"https://github\.com/({SLUG})(?=$|[/\s?#),;:])", re.IGNORECASE
)
FFMPEG_FLAGS = getattr(subprocess, "CREATE_NO_WINDOW", 0)


def github_slug(brief: str) -> str | None:
    match = GITHUB_URL.search(brief)
    if match is None:
        return None
    slug = match[1].rstrip(".").removesuffix(".git")
    return (
        slug
        if re.fullmatch(SLUG, slug) and slug.split("/")[1] not in {".", ".."}
        else None
    )


class _Trending(HTMLParser):
    slug: str | None = None
    article = False
    heading = False

    def __init__(self, seen: Collection[str]) -> None:
        super().__init__()
        self.seen = {slug.casefold() for slug in seen}

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "article":
            self.article = True
        elif tag == "h2" and self.article:
            self.heading = True
        elif tag == "a" and self.heading and not self.slug:
            href = (dict(attrs).get("href") or "").removeprefix("/")
            if re.fullmatch(SLUG, href) and href.casefold() not in self.seen:
                self.slug = href

    def handle_endtag(self, tag: str) -> None:
        if tag in {"article", "h2"}:
            self.heading = False
        if tag == "article":
            self.article = False


def trending_slug(html: str, seen: Collection[str] = ()) -> str | None:
    parser = _Trending(seen)
    parser.feed(html)
    return parser.slug


class _TrendingList(HTMLParser):
    """Collect every repository heading from one GitHub Trending page."""

    article = 0
    heading = 0

    def __init__(self) -> None:
        super().__init__()
        self.slugs: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "article":
            self.article += 1
        elif tag == "h2" and self.article:
            self.heading += 1
        elif tag == "a" and self.heading:
            href = (dict(attrs).get("href") or "").removeprefix("/")
            if re.fullmatch(SLUG, href) and href not in self.slugs:
                self.slugs.append(href)

    def handle_endtag(self, tag: str) -> None:
        if tag == "h2":
            self.heading = max(0, self.heading - 1)
        if tag == "article":
            self.article = max(0, self.article - 1)


def trending_slugs(
    html: str, limit: int = 5, seen: Collection[str] = (),
) -> list[str]:
    """Return up to ``limit`` new repositories in page order."""
    parser = _TrendingList()
    parser.feed(html)
    blocked = {slug.casefold() for slug in seen}
    chosen: list[str] = []
    for slug in parser.slugs:
        if slug.casefold() in blocked:
            continue
        chosen.append(slug)
        blocked.add(slug.casefold())
        if len(chosen) >= limit:
            break
    return chosen


def repositories(count: int = 5, seen: Collection[str] = ()) -> list[dict[str, object]]:
    """Read public metadata for several Trending repositories in one pass."""
    count = max(1, min(int(count), 8))
    with httpx.Client(timeout=15, follow_redirects=False, trust_env=False) as client:
        page = client.get("https://github.com/trending", params={"since": "daily"})
        page.raise_for_status()
        slugs = trending_slugs(page.text, count, seen)
        if not slugs:
            raise ValueError("GitHub Trending did not return public repositories.")
        found: list[dict[str, object]] = []
        for slug in slugs:
            response = client.get(
                f"https://api.github.com/repos/{slug}",
                headers={"Accept": "application/vnd.github+json"},
            )
            response.raise_for_status()
            info = response.json()
            found.append(
                {
                    "slug": slug,
                    "url": f"https://github.com/{slug}",
                    "description": " ".join((info.get("description") or "").split())[:320],
                    "language": str(info.get("language") or "Unspecified")[:60],
                    "stars": int(info.get("stargazers_count") or 0),
                    "selection": "daily-trending",
                }
            )
    return found


def saved_repository(brief: str) -> str | None:
    _, marker, source = brief.rpartition("\nGitHub source: ")
    if marker:
        return github_slug(source.splitlines()[0]) if source else None
    return None


def repository(brief: str, seen: Collection[str] = ()) -> dict[str, str]:
    slug = github_slug(brief)
    mode = "specified" if slug else "daily-trending"
    with httpx.Client(timeout=12, follow_redirects=False, trust_env=False) as client:
        if slug is None:
            page = client.get("https://github.com/trending", params={"since": "daily"})
            page.raise_for_status()
            slug = trending_slug(page.text, seen)
            if not slug:
                raise ValueError("GitHub Trending did not return a public repository.")
        response = client.get(
            f"https://api.github.com/repos/{slug}",
            headers={"Accept": "application/vnd.github+json"},
        )
        response.raise_for_status()
    info = response.json()
    return {
        "slug": slug,
        "url": f"https://github.com/{slug}",
        "description": " ".join((info.get("description") or "").split())[:320],
        "language": str(info.get("language") or "Unspecified")[:60],
        "selection": mode,
    }


def host_root() -> Path:
    return resource_root() / "characters" / "Sascha"


def usable_voiceover(text: str) -> bool:
    return 32 <= len(text.split()) <= 95 and not re.search(
        r"\b(?:voiceover|grafik|bild|szene|schlusskarte|einblendung|onscreen)\s*:",
        text,
        re.IGNORECASE,
    )


def local_role_text(role: str, repo: dict[str, str], context: list[dict]) -> str:
    name = repo["slug"].split("/", 1)[1]
    description = repo["description"]
    if role == "researcher":
        return f"GitHub: {repo['url']}\nBeschreibung: {description}\nSprache: {repo['language']}"
    if role == "writer":
        source = (
            f"Auf GitHub wird es so beschrieben: {description.rstrip('.')}."
            if description
            else ""
        )
        return (
            f"Voiceover: Heute schauen wir auf {name}. {source} "
            "Wenn du wissen willst, ob das Projekt in deinen Alltag passt, beginne mit dem Beispiel "
            "in der README. Dort siehst du, welches Problem die Entwickler lösen wollen und welche "
            "Voraussetzungen sie nennen. Schau danach, ob dieses Beispiel zu deinem eigenen Projekt passt. "
            "So bekommst du schneller einen Eindruck, als wenn du nur auf die Sterne schaust."
        )
    if role == "cinematographer":
        return (
            f"Shot 1: 9s | {name} | GitHub → Repository im Fokus\n"
            "Shot 2: 9s | Worum geht es? | Beschreibung → Ziel\n"
            "Shot 3: 9s | Ein Blick in die README | Beispiel → Voraussetzungen\n"
            "Shot 4: 9s | Passt es zu dir? | Eigenes Projekt → Anwendungsfall\n"
            "Shot 5: 9s | Quelle auf GitHub | README → Projektseite"
        )
    writer = next((item["text"] for item in context if item["role"] == "writer"), "")
    if not writer.strip():
        return "Der Sprechertext fehlt."
    findings = copy_findings(writer)
    if findings:
        return "Sprechertext prüfen: " + "; ".join(finding.rule for finding in findings)
    return f"Sprechertext vorhanden. Keine Treffer im Werbephrasen-Check. Quelle: {repo['url']}"


def available() -> bool:
    root = host_root()
    return (root / "references" / "master.jpg").is_file() and (
        root / "clips" / "sascha_hook_test_001.mp4"
    ).is_file()


def host_poses(root: Path) -> list[Image.Image]:
    """Make feathered mouth poses from Sascha's own existing reference take."""
    with Image.open(root / "references" / "master.jpg") as source:
        plate = (
            source.convert("RGB")
            .crop((250, 12, 1146, 684))
            .resize(HOST_SIZE, Image.Resampling.LANCZOS)
        )
    fragment = subprocess.check_output(
        [
            "ffmpeg",
            "-v",
            "error",
            "-ss",
            "1.0",
            "-i",
            str(root / "clips" / "sascha_hook_test_001.mp4"),
            "-frames:v",
            "1",
            "-f",
            "image2pipe",
            "-vcodec",
            "png",
            "-",
        ],
        timeout=20,
        creationflags=FFMPEG_FLAGS,
    )
    with Image.open(io.BytesIO(fragment)) as take:
        mouth = (
            take.convert("RGB")
            .crop((319, 443, 407, 499))
            .resize((43, 26), Image.Resampling.LANCZOS)
        )
    mask = Image.new("L", mouth.size)
    ImageDraw.Draw(mask).ellipse((3, 2, 39, 23), fill=255)
    mask = mask.filter(ImageFilter.GaussianBlur(2.4))
    opened = plate.copy()
    opened.paste(mouth, (219, 152), mask)
    return [Image.blend(plate, opened, index / 12) for index in range(13)]


def presented_path(video: Path) -> Path:
    return video.with_name(f"{video.stem}-sascha.mp4")


def render_host(video: Path, width: int, height: int) -> Path:
    poses = host_poses(host_root())
    raw = subprocess.check_output(
        [
            "ffmpeg",
            "-v",
            "error",
            "-i",
            str(video),
            "-vn",
            "-ac",
            "1",
            "-ar",
            "8000",
            "-f",
            "s16le",
            "-",
        ],
        timeout=60,
        creationflags=FFMPEG_FLAGS,
    )
    samples = np.frombuffer(raw, dtype="<i2").astype(np.float32)
    if not samples.size:
        raise ValueError("Sascha needs a narration track.")
    fps = 24
    frame_count = int(np.ceil(samples.size / 8000 * fps))
    levels = []
    for frame in range(frame_count):
        middle = round((frame + 0.5) * 8000 / fps)
        window = samples[max(0, middle - 235) : middle + 235]
        levels.append(float(np.sqrt(np.mean(np.square(window)))) if window.size else 0)
    loud = max(300, float(np.percentile(levels, 85)))
    frames = [pose.tobytes() for pose in poses]
    with TemporaryDirectory(prefix="studio-sascha-", dir=video.parent) as temp:
        out = Path(temp) / "host.mp4"
        # Reframe the existing full-height diagram into the upper half. The
        # desk photo fills the lower half with the same crop in every episode.
        overlay = (
            "[0:v]split[canvas][art];"
            "[canvas]drawbox=x=0:y=0:w=iw:h=ih:c=0x091726:t=fill[bg];"
            f"[art]crop=iw:ih*0.75:0:ih*0.06,scale={width}:{int(height * 0.54)}:"
            "force_original_aspect_ratio=decrease[diagram];"
            "[bg][diagram]overlay=(W-w)/2:H*0.01:format=auto[stack];"
            f"[1:v]scale={width}:{int(height * 0.45)}:force_original_aspect_ratio=increase,"
            f"crop={width}:{int(height * 0.45)}[host];"
            "[stack][host]overlay=0:H-h:format=auto,format=yuv420p[out]"
        )
        command = [
            "ffmpeg",
            "-v",
            "error",
            "-y",
            "-i",
            str(video),
            "-f",
            "rawvideo",
            "-pixel_format",
            "rgb24",
            "-video_size",
            "480x360",
            "-framerate",
            str(fps),
            "-i",
            "pipe:0",
            "-filter_complex",
            overlay,
            "-map",
            "[out]",
            "-map",
            "0:a",
            "-c:v",
            "libx264",
            "-preset",
            "veryfast",
            "-crf",
            "20",
            "-c:a",
            "copy",
            "-movflags",
            "+faststart",
            str(out),
        ]
        # Stream frames into FFmpeg so long episodes do not allocate raw-video buffers.
        with subprocess.Popen(
            command,
            stdin=subprocess.PIPE,
            stderr=subprocess.PIPE,
            creationflags=FFMPEG_FLAGS,
        ) as process:
            assert process.stdin is not None
            assert process.stderr is not None
            movement = 0.0
            try:
                for level in levels:
                    target = float(np.clip((level - loud * 0.17) / (loud * 0.80), 0, 1))
                    movement = 0.36 * movement + 0.64 * target
                    process.stdin.write(frames[round(movement * 12)])
            except BrokenPipeError:
                pass
            finally:
                process.stdin.close()
            error = process.stderr.read()
            status = process.wait()
        if status:
            raise ValueError(
                f"Sascha could not be composited ({error.decode(errors='replace')[:180]})."
            )
        out.replace(presented_path(video))
    return presented_path(video)
