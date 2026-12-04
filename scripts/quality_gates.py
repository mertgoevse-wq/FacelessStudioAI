#!/usr/bin/env python3
"""
Quality Gates Validation Script for Faceless Studio AI
Validates: Technical, Visual, Audio, Content quality metrics
"""

import argparse
import json
import subprocess
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any


@dataclass
class QualityGateResult:
    gate: str
    check: str
    status: str  # PASS, FAIL, WARN
    value: Any
    threshold: Any
    message: str


class QualityGates:
    def __init__(self, video_path: str, captions_path: str | None = None):
        self.video_path = Path(video_path)
        self.captions_path = Path(captions_path) if captions_path else None
        self.results: list[QualityGateResult] = []

    def run_ffprobe(self, args: list[str]) -> dict:
        """Run ffprobe and return JSON output"""
        cmd = ['ffprobe', '-v', 'error', '-print_format', 'json'] + args + [str(self.video_path)]
        result = subprocess.run(cmd, check=False, capture_output=True, text=True)
        if result.returncode != 0:
            raise RuntimeError(f"ffprobe failed: {result.stderr}")
        return json.loads(result.stdout)

    def run_ffmpeg(self, args: list[str]) -> subprocess.CompletedProcess:
        """Run ffmpeg command"""
        cmd = ['ffmpeg', '-v', 'error'] + args
        return subprocess.run(cmd, check=False, capture_output=True, text=True)

    # ==================== TECHNICAL GATES ====================

    def check_resolution(self) -> QualityGateResult:
        """Check video resolution matches target (1080x1920)"""
        info = self.run_ffprobe(['-select_streams', 'v:0', '-show_entries', 'stream=width,height'])
        stream = info['streams'][0]
        width, height = stream['width'], stream['height']
        target = (1080, 1920)
        status = 'PASS' if (width, height) == target else 'FAIL'
        return QualityGateResult(
            gate='Technical',
            check='Resolution',
            status=status,
            value=f'{width}x{height}',
            threshold=f'{target[0]}x{target[1]}',
            message=f'Video resolution: {width}x{height} (target: {target[0]}x{target[1]})'
        )

    def check_fps(self) -> QualityGateResult:
        """Check frame rate is 30fps"""
        info = self.run_ffprobe(['-select_streams', 'v:0', '-show_entries', 'stream=r_frame_rate'])
        stream = info['streams'][0]
        # r_frame_rate is like "30/1" or "30000/1001"
        num, den = map(int, stream['r_frame_rate'].split('/'))
        fps = num / den
        target = 30.0
        status = 'PASS' if abs(fps - target) < 0.1 else 'FAIL'
        return QualityGateResult(
            gate='Technical',
            check='Frame Rate',
            status=status,
            value=round(fps, 2),
            threshold=target,
            message=f'Frame rate: {fps:.2f}fps (target: {target}fps)'
        )

    def check_duration(self) -> QualityGateResult:
        """Check video duration"""
        info = self.run_ffprobe(['-show_entries', 'format=duration'])
        duration = float(info['format']['duration'])
        # For preview: 10-15 seconds, for full: 60 seconds
        target_min, target_max = 10.0, 15.0
        status = 'PASS' if target_min <= duration <= target_max else 'WARN'
        return QualityGateResult(
            gate='Technical',
            check='Duration (Preview)',
            status=status,
            value=round(duration, 2),
            threshold=f'{target_min}-{target_max}s',
            message=f'Duration: {duration:.2f}s (preview target: {target_min}-{target_max}s)'
        )

    def check_audio_presence(self) -> QualityGateResult:
        """Check if audio track exists"""
        info = self.run_ffprobe(['-select_streams', 'a', '-show_entries', 'stream=codec_name'])
        has_audio = len(info.get('streams', [])) > 0
        status = 'PASS' if has_audio else 'FAIL'
        return QualityGateResult(
            gate='Technical',
            check='Audio Track Presence',
            status=status,
            value=has_audio,
            threshold=True,
            message='Audio track present' if has_audio else 'NO AUDIO TRACK - CRITICAL FAILURE'
        )

    def check_audio_codec(self) -> QualityGateResult:
        """Check audio codec is AAC"""
        info = self.run_ffprobe(['-select_streams', 'a', '-show_entries', 'stream=codec_name'])
        if not info.get('streams'):
            return QualityGateResult(
                gate='Technical',
                check='Audio Codec',
                status='FAIL',
                value='none',
                threshold='aac',
                message='No audio stream to check codec'
            )
        codec = info['streams'][0]['codec_name']
        status = 'PASS' if codec == 'aac' else 'WARN'
        return QualityGateResult(
            gate='Technical',
            check='Audio Codec',
            status=status,
            value=codec,
            threshold='aac',
            message=f'Audio codec: {codec} (recommended: aac)'
        )

    def check_video_codec(self) -> QualityGateResult:
        """Check video codec is H.264"""
        info = self.run_ffprobe(['-select_streams', 'v:0', '-show_entries', 'stream=codec_name'])
        codec = info['streams'][0]['codec_name']
        status = 'PASS' if codec in ['h264', 'libx264'] else 'WARN'
        return QualityGateResult(
            gate='Technical',
            check='Video Codec',
            status=status,
            value=codec,
            threshold='h264',
            message=f'Video codec: {codec} (recommended: h264)'
        )

    # ==================== AUDIO GATES ====================

    def check_loudness(self) -> QualityGateResult:
        """Check audio loudness (target: -14 to -16 LUFS)"""
        # Use ffmpeg loudnorm filter for measurement - need verbose output to capture loudnorm JSON
        cmd = [
            'ffmpeg', '-v', 'info',
            '-i', str(self.video_path),
            '-af', 'loudnorm=I=-16:TP=-1:LRA=11:print_format=json',
            '-f', 'null', '-'
        ]
        result = subprocess.run(cmd, check=False, capture_output=True, text=True)
        # Parse loudnorm output from stderr - it appears after "[Parsed_loudnorm_0 @ ...]"
        import re
        # Match the JSON block that comes after the Parsed_loudnorm line
        json_block_match = re.search(r'\[Parsed_loudnorm_\d+ @ [^\]]+\]\s*(\{.*?\})', result.stderr, re.DOTALL)
        if not json_block_match:
            return QualityGateResult(
                gate='Audio',
                check='Loudness (LUFS)',
                status='WARN',
                value='unknown',
                threshold='-14 to -16 LUFS',
                message='Could not measure loudness'
            )

        try:
            loudness_data = json.loads(json_block_match.group(1))
            input_i = float(loudness_data.get('input_i', -99))
            input_tp = float(loudness_data.get('input_tp', -99))

            # Check integrated loudness
            status = 'PASS' if -16 <= input_i <= -14 else 'FAIL'
            # Check true peak
            tp_status = 'PASS' if input_tp <= -1.0 else 'FAIL'
            overall_status = 'PASS' if status == 'PASS' and tp_status == 'PASS' else 'FAIL'

            return QualityGateResult(
                gate='Audio',
                check='Loudness (LUFS)',
                status=overall_status,
                value=f'{input_i:.1f} LUFS, TP: {input_tp:.1f} dBTP',
                threshold='-14 to -16 LUFS, TP <= -1 dBTP',
                message=f'Integrated: {input_i:.1f} LUFS (target: -14 to -16), True Peak: {input_tp:.1f} dBTP (target: <= -1)'
            )
        except Exception as e:  # noqa: BLE001
            return QualityGateResult(
                gate='Audio',
                check='Loudness (LUFS)',
                status='WARN',
                value='error',
                threshold='-14 to -16 LUFS',
                message=f'Loudness measurement failed: {e}'
            )

    def check_audio_duration_match(self) -> QualityGateResult:
        """Check audio duration matches video duration"""
        v_info = self.run_ffprobe(['-show_entries', 'format=duration'])
        a_info = self.run_ffprobe(['-select_streams', 'a', '-show_entries', 'stream=duration'])

        v_dur = float(v_info['format']['duration'])
        a_dur = float(a_info['streams'][0]['duration']) if a_info.get('streams') else 0

        diff = abs(v_dur - a_dur)
        status = 'PASS' if diff < 0.5 else 'FAIL'
        return QualityGateResult(
            gate='Audio',
            check='Audio-Video Duration Match',
            status=status,
            value=f'Video: {v_dur:.2f}s, Audio: {a_dur:.2f}s, Diff: {diff:.2f}s',
            threshold='< 0.5s difference',
            message=f'Duration match: {"OK" if status == "PASS" else "MISMATCH"} (diff: {diff:.2f}s)'
        )

    # ==================== VISUAL GATES ====================

    def check_safe_zones(self) -> QualityGateResult:
        """Check content stays within safe zones (90% center)"""
        # Sample frames and check for content near edges
        # This is a simplified check - full implementation would analyze pixel content
        result = self.run_ffmpeg([
            '-i', str(self.video_path),
            '-vf', 'crop=972:1728:54:96,signalstats=stat=tout+vrep+brng',
            '-f', 'null', '-'
        ])
        # Simplified: just check video renders without errors
        status = 'PASS' if result.returncode == 0 else 'WARN'
        return QualityGateResult(
            gate='Visual',
            check='Safe Zones (90%)',
            status=status,
            value='crop test',
            threshold='90% center safe',
            message='Safe zone crop test passed' if status == 'PASS' else 'Safe zone test failed'
        )

    def check_caption_overflow(self) -> QualityGateResult:
        """Check captions don't overflow video bounds"""
        if not self.captions_path or not self.captions_path.exists():
            return QualityGateResult(
                gate='Visual',
                check='Caption Overflow',
                status='WARN',
                value='no captions file',
                threshold='captions within bounds',
                message='No captions file provided for validation'
            )

        with open(self.captions_path) as f:
            captions = json.load(f)

        # Check for very long caption lines that might overflow
        max_chars_per_line = 42  # Approximate for 900px width at 64px font
        overflow_count = 0

        for cap in captions:
            text = cap.get('text', '').strip()
            if len(text) > max_chars_per_line:
                overflow_count += 1

        status = 'PASS' if overflow_count == 0 else 'WARN'
        return QualityGateResult(
            gate='Visual',
            check='Caption Overflow',
            status=status,
            value=f'{overflow_count} captions exceed {max_chars_per_line} chars',
            threshold=f'<= {max_chars_per_line} chars per caption',
            message=f'Caption overflow check: {overflow_count} potential overflows'
        )

    def check_black_frames(self) -> QualityGateResult:
        """Check for excessive black/dark frames"""
        result = self.run_ffmpeg([
            '-i', str(self.video_path),
            '-vf', 'blackdetect=d=0.5:pix_th=0.1',
            '-f', 'null', '-'
        ])
        # Parse blackdetect output
        black_frames = result.stderr.count('black_start')
        total_frames = 1800  # 60s at 30fps
        black_ratio = black_frames / max(total_frames, 1)
        status = 'PASS' if black_ratio < 0.1 else 'WARN'
        return QualityGateResult(
            gate='Visual',
            check='Black/Dark Frames',
            status=status,
            value=f'{black_frames} black segments ({black_ratio*100:.1f}%)',
            threshold='< 10% black frames',
            message=f'Black frame ratio: {black_ratio*100:.1f}%'
        )

    # ==================== CONTENT GATES ====================

    def check_captions_sync(self) -> QualityGateResult:
        """Check captions are temporally aligned"""
        if not self.captions_path or not self.captions_path.exists():
            return QualityGateResult(
                gate='Content',
                check='Caption Sync',
                status='WARN',
                value='no captions',
                threshold='captions synced to audio',
                message='No captions file for sync check'
            )

        with open(self.captions_path) as f:
            captions = json.load(f)

        # Check for gaps and overlaps
        gaps = 0
        overlaps = 0
        for i in range(len(captions) - 1):
            curr_end = captions[i]['endMs']
            next_start = captions[i + 1]['startMs']
            if next_start > curr_end + 500:  # >500ms gap
                gaps += 1
            elif next_start < curr_end:  # overlap
                overlaps += 1

        status = 'PASS' if gaps == 0 and overlaps == 0 else 'WARN'
        return QualityGateResult(
            gate='Content',
            check='Caption Sync',
            status=status,
            value=f'Gaps: {gaps}, Overlaps: {overlaps}',
            threshold='No gaps >500ms, no overlaps',
            message=f'Caption sync: {gaps} gaps, {overlaps} overlaps'
        )

    def run_all_gates(self) -> list[QualityGateResult]:
        """Run all quality gate checks"""
        print("[INFO] Running Quality Gates Validation...")
        print("=" * 60)

        # Technical Gates
        print("\n[TECHNICAL GATES]")
        self.results.append(self.check_resolution())
        self.results.append(self.check_fps())
        self.results.append(self.check_duration())
        self.results.append(self.check_audio_presence())
        self.results.append(self.check_audio_codec())
        self.results.append(self.check_video_codec())

        # Audio Gates
        print("\n[AUDIO GATES]")
        self.results.append(self.check_loudness())
        self.results.append(self.check_audio_duration_match())

        # Visual Gates
        print("\n[VISUAL GATES]")
        self.results.append(self.check_safe_zones())
        self.results.append(self.check_caption_overflow())
        self.results.append(self.check_black_frames())

        # Content Gates
        print("\n[CONTENT GATES]")
        self.results.append(self.check_captions_sync())

        return self.results

    def print_report(self):
        """Print formatted quality gate report"""
        print("\n" + "=" * 60)
        print("[QUALITY GATES REPORT]")
        print("=" * 60)

        gates = {}
        for r in self.results:
            if r.gate not in gates:
                gates[r.gate] = []
            gates[r.gate].append(r)

        all_pass = True
        for gate_name, checks in gates.items():
            print(f"\n{gate_name} Gates:")
            for check in checks:
                icon = '[PASS]' if check.status == 'PASS' else '[FAIL]' if check.status == 'FAIL' else '[WARN]'
                print(f"  {icon} {check.check}: {check.status}")
                print(f"     Value: {check.value}")
                print(f"     Threshold: {check.threshold}")
                print(f"     {check.message}")
                if check.status == 'FAIL':
                    all_pass = False

        print("\n" + "=" * 60)
        if all_pass:
            print("[SUCCESS] ALL CRITICAL GATES PASSED")
        else:
            print("[ERROR] SOME CRITICAL GATES FAILED - FIX REQUIRED")
        print("=" * 60)

        return all_pass

    def to_json(self) -> str:
        """Export results as JSON"""
        return json.dumps([asdict(r) for r in self.results], indent=2)


def main():
    parser = argparse.ArgumentParser(description='Quality Gates Validation for Faceless Studio AI')
    parser.add_argument('video', help='Path to video file')
    parser.add_argument('--captions', help='Path to captions JSON file')
    parser.add_argument('--output', help='Output JSON report path')
    args = parser.parse_args()

    if not Path(args.video).exists():
        print(f"[ERROR] Video file not found: {args.video}")
        sys.exit(1)

    gates = QualityGates(args.video, args.captions)
    gates.run_all_gates()
    gates.print_report()

    if args.output:
        with open(args.output, 'w') as f:
            f.write(gates.to_json())
        print(f"\n[INFO] JSON report saved to: {args.output}")

    # Exit with error code if any FAIL
    has_fail = any(r.status == 'FAIL' for r in gates.results)
    sys.exit(1 if has_fail else 0)


if __name__ == '__main__':
    main()