#!/usr/bin/env python3
"""Extract audio from a video and transcribe it with OpenAI Whisper.

Outputs:
    - <basename>.srt       standard SRT subtitle
    - <basename>_timed.txt human-readable text with timestamps per line
"""
import argparse
import os
import subprocess
import sys
import tempfile
from pathlib import Path

import whisper


def extract_audio(video_path: Path, wav_path: Path, sample_rate: int = 16000) -> None:
    cmd = [
        "ffmpeg",
        "-y",
        "-i", str(video_path),
        "-vn",
        "-acodec", "pcm_s16le",
        "-ar", str(sample_rate),
        "-ac", "1",
        str(wav_path),
    ]
    subprocess.run(cmd, check=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)


def format_time(seconds: float, include_hours: bool = False) -> str:
    millis = int((seconds % 1) * 1000)
    secs = int(seconds % 60)
    mins = int((seconds // 60) % 60)
    if include_hours:
        hours = int(seconds // 3600)
        return f"{hours:02d}:{mins:02d}:{secs:02d},{millis:03d}"
    return f"{mins:02d}:{secs:02d}.{millis:03d}"


def write_srt(segments, srt_path: Path) -> None:
    with srt_path.open("w", encoding="utf-8") as f:
        for i, seg in enumerate(segments, start=1):
            f.write(f"{i}\n")
            f.write(f"{format_time(seg['start'], include_hours=True)} --> {format_time(seg['end'], include_hours=True)}\n")
            f.write(f"{seg['text'].strip()}\n\n")


def write_timed_text(segments, txt_path: Path) -> None:
    with txt_path.open("w", encoding="utf-8") as f:
        for seg in segments:
            start = format_time(seg["start"])
            end = format_time(seg["end"])
            text = seg["text"].strip()
            f.write(f"[{start} --> {end}] {text}\n")


def main() -> int:
    parser = argparse.ArgumentParser(description="Transcribe a video to subtitles with Whisper.")
    parser.add_argument("video", type=Path, help="Path to the input video file.")
    parser.add_argument("--output-dir", "-o", type=Path, default=Path("output"),
                        help="Directory to write output files (default: output).")
    parser.add_argument("--model", "-m", default="small",
                        help="Whisper model size: tiny, base, small, medium, large (default: small).")
    parser.add_argument("--language", "-l", default=None,
                        help="Language code, e.g. zh, en. Auto-detect if not set.")
    parser.add_argument("--keep-wav", action="store_true", help="Keep the intermediate WAV file.")
    args = parser.parse_args()

    if not args.video.exists():
        print(f"Error: video not found: {args.video}", file=sys.stderr)
        return 1

    args.output_dir.mkdir(parents=True, exist_ok=True)
    basename = args.video.stem

    with tempfile.TemporaryDirectory() as tmpdir:
        wav_path = Path(tmpdir) / f"{basename}.wav"
        print(f"Extracting audio to {wav_path} ...")
        extract_audio(args.video, wav_path)

        print(f"Loading Whisper model '{args.model}' (first run downloads weights) ...")
        model = whisper.load_model(args.model)

        print("Transcribing ...")
        result = model.transcribe(str(wav_path), language=args.language, verbose=False)

        detected = result.get("language", "unknown")
        print(f"Detected language: {detected}")

        segments = result.get("segments", [])
        if not segments:
            print("No speech detected.", file=sys.stderr)
            return 0

        srt_path = args.output_dir / f"{basename}.srt"
        timed_txt_path = args.output_dir / f"{basename}_timed.txt"

        write_srt(segments, srt_path)
        write_timed_text(segments, timed_txt_path)

        print(f"Saved SRT:        {srt_path}")
        print(f"Saved timed TXT:  {timed_txt_path}")

        if args.keep_wav:
            kept_wav = args.output_dir / f"{basename}_audio.wav"
            wav_path.rename(kept_wav)
            print(f"Saved audio WAV:  {kept_wav}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
