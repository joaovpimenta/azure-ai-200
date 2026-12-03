#!/usr/bin/env python3
"""
tools/tts/synthesize_local.py
Local synthesizer and GitHub Releases publisher for Azure AI-200 Study Hub using Kokoro Dora.
Handles Windows Unicode path workarounds for espeak-ng and invokes Stremio FFmpeg.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import wave
from pathlib import Path
from typing import Any

# Default settings
DEFAULT_VOICE = "pf_dora"
DEFAULT_SPEED = 1.0
SAMPLE_RATE = 24000
BITRATE_KBPS = "128k"

# Paths
REPO_ROOT = Path(__file__).resolve().parent.parent.parent
TECH_TOPICS_ROOT = REPO_ROOT.parent / "tech-topics"
LOCAL_KOKORO_DIR = TECH_TOPICS_ROOT / ".local" / "kokoro"
DEFAULT_MODEL = LOCAL_KOKORO_DIR / "models" / "kokoro-v1.0.onnx"
DEFAULT_VOICES = LOCAL_KOKORO_DIR / "models" / "voices-v1.0.bin"
LOCAL_APP_DATA = os.environ.get("LOCALAPPDATA")
_default_ffmpeg_dir = (
    Path(LOCAL_APP_DATA) / "Programs" / "LNV" / "Stremio-4"
    if LOCAL_APP_DATA
    else None
)
FFMPEG_BIN_DIR = os.environ.get("FFMPEG_BIN_DIR")
STREMIO_BIN_DIR = Path(FFMPEG_BIN_DIR) if FFMPEG_BIN_DIR else _default_ffmpeg_dir
SCRATCH_DIR = Path(
    os.environ.get(
        "AZURE_AI200_TTS_SCRATCH",
        str(Path(tempfile.gettempdir()) / "azure-ai-200-tts"),
    )
)
ESPEAK_DATA_DIR = Path(
    os.environ.get("ESPEAK_DATA_DIR", str(SCRATCH_DIR / "espeak-ng-data"))
)


def ensure_environment():
    """Ensure FFmpeg and espeak-ng environment variables and paths are ready."""
    if STREMIO_BIN_DIR and STREMIO_BIN_DIR.is_dir():
        current_path = os.environ.get("PATH", "")
        if str(STREMIO_BIN_DIR) not in current_path:
            os.environ["PATH"] = f"{STREMIO_BIN_DIR};{current_path}"

    if not ESPEAK_DATA_DIR.is_dir():
        # Fallback copy if scratch dir was cleaned
        src_data = LOCAL_KOKORO_DIR / ".venv" / "Lib" / "site-packages" / "espeakng_loader" / "espeak-ng-data"
        if src_data.is_dir():
            ESPEAK_DATA_DIR.mkdir(parents=True, exist_ok=True)
            for item in src_data.rglob("*"):
                rel = item.relative_to(src_data)
                dest = ESPEAK_DATA_DIR / rel
                if item.is_dir():
                    dest.mkdir(parents=True, exist_ok=True)
                else:
                    shutil.copy2(item, dest)


def normalize_narration_text(text: str) -> str:
    if not text or not isinstance(text, str):
        return ""
    cleaned = re.sub(r"==([^=\r\n]+)==", r"\1", text)
    cleaned = re.sub(r"`([^`]+)`", r"\1", cleaned)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return cleaned


def split_into_sentences(text: str, max_chars: int = 300) -> list[str]:
    cleaned = normalize_narration_text(text)
    if not cleaned:
        return []

    raw_sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", cleaned) if s.strip()]
    segments: list[str] = []

    for sentence in raw_sentences:
        if len(sentence) <= max_chars:
            segments.append(sentence)
            continue

        words = sentence.split(" ")
        current = ""
        for word in words:
            candidate = f"{current} {word}".strip() if current else word
            if len(candidate) <= max_chars:
                current = candidate
            else:
                if current:
                    segments.append(current)
                current = word
        if current:
            segments.append(current)

    return segments


def build_chapter_plan(entry: dict[str, Any], voice: str = DEFAULT_VOICE, speed: float = DEFAULT_SPEED) -> dict[str, Any]:
    slug = entry.get("slug") or entry.get("id") or "unknown"
    title = entry.get("title") or slug
    tldr = entry.get("tldr") or ""
    body_narration = entry.get("narrationText") or ""

    full_script_parts = [body_narration] if body_narration else [p for p in [title, tldr] if p]
    full_script = ". ".join(full_script_parts)
    sentences = split_into_sentences(full_script)

    chapters = []
    estimated_cursor = 0.0
    for idx, sentence in enumerate(sentences):
        duration = round(max(1.2, len(sentence) / (14.0 * max(0.5, speed))), 2)
        chapters.append(
            {
                "index": idx,
                "block_index": 0 if idx < 2 else idx - 1,
                "sentence_index": idx,
                "text": sentence,
                "start": round(estimated_cursor, 2),
                "end": round(estimated_cursor + duration, 2),
            }
        )
        estimated_cursor += duration + 0.38

    return {
        "version": 2,
        "slug": slug,
        "title": title,
        "voice": voice,
        "speed": speed,
        "chapters": chapters,
    }


def source_hash(entry: dict[str, Any], voice: str, speed: float) -> str:
    payload = json.dumps([entry["slug"], entry.get("narrationText"), voice, speed,
                          "kokoro-v1.0/model-files-v1.1/0.6.1", "pt-br", 1], ensure_ascii=False)
    return hashlib.sha256(payload.encode()).hexdigest()


def audio_duration(path: Path) -> float:
    result = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                             "-of", "default=noprint_wrappers=1:nokey=1", str(path)],
                            check=True, capture_output=True, text=True)
    duration = float(result.stdout.strip())
    if not math.isfinite(duration) or duration <= 0:
        raise ValueError(f"Invalid audio duration: {path}")
    return duration


def generate_release_notes(entry: dict[str, Any], plan: dict[str, Any], duration: float) -> str:
    slug = entry["slug"]
    title = entry.get("title", slug)
    chapter_cat = entry.get("category", "")
    minutes = int(duration // 60)
    seconds = int(duration % 60)
    duration_fmt = f"{minutes:02d}:{seconds:02d}"

    lines = [
        f"# Azure AI-200 Áudio — {title}",
        "",
        f"- **Slug:** `{slug}`",
        f"- **Categoria:** {chapter_cat}",
        f"- **Duração:** {duration_fmt} ({duration:.1f}s)",
        f"- **Voz:** Kokoro Dora (`pf_dora`), PT-BR, 1.00x",
        f"- **Capítulos:** {len(plan['chapters'])} sentenças mapeadas",
        "",
        "## Capítulos e Timestamps",
        "",
        "| Início | Fim | Trecho |",
        "|---|---|---|",
    ]

    for ch in plan["chapters"]:
        start_m = int(ch["start"] // 60)
        start_s = int(ch["start"] % 60)
        end_m = int(ch["end"] // 60)
        end_s = int(ch["end"] % 60)
        start_str = f"{start_m:02d}:{start_s:02d}"
        end_str = f"{end_m:02d}:{end_s:02d}"
        snippet = ch["text"][:80].replace("|", "\\|") + ("..." if len(ch["text"]) > 80 else "")
        lines.append(f"| {start_str} | {end_str} | {snippet} |")

    lines.append("")
    lines.append("---")
    lines.append("*Áudio gerado automaticamente com Kokoro-82M ONNX e voz pf_dora.*")

    public_chapters = {
        "version": plan.get("version", 2),
        "chapters": [
            {key: ch[key] for key in ("start", "block_index", "sentence_index") if key in ch}
            for ch in plan.get("chapters", [])
        ],
    }
    lines.append("")
    lines.append("<!-- TECH_TOPICS_CHAPTERS_V1")
    lines.append(json.dumps(public_chapters, ensure_ascii=False, separators=(",", ":")))
    lines.append("-->")
    return "\n".join(lines)


def synthesize_entry(entry: dict[str, Any], engine: Any, output_dir: Path, voice: str, speed: float, force: bool = False) -> dict[str, Any]:
    import numpy as np

    slug = entry["slug"]
    directory = output_dir / slug
    directory.mkdir(parents=True, exist_ok=True)

    final_mp3 = directory / f"{slug}.mp3"
    chapters_file = directory / "chapters.json"
    expected_hash = source_hash(entry, voice, speed)

    # Check if already synthesized and verified
    if not force and final_mp3.is_file() and chapters_file.is_file():
        try:
            cached_plan = json.loads(chapters_file.read_text(encoding="utf-8"))
            if cached_plan.get("sourceHash") == expected_hash and cached_plan.get("timing") == "measured":
                dur = audio_duration(final_mp3)
                print(f"  [REUSE] {slug} já sintetizado ({dur:.1f}s)", flush=True)
                return cached_plan
        except Exception:
            pass

    plan = build_chapter_plan(entry, voice, speed)
    wav_path = directory / "narration.wav"
    sample_count = 0
    sample_rate = None

    t0 = time.time()
    with wave.open(str(wav_path), "wb") as output:
        output.setnchannels(1)
        output.setsampwidth(2)

        for chapter in plan["chapters"]:
            samples, rate = engine.create(chapter["text"], voice=voice, speed=speed, lang="pt-br")
            if sample_rate is None:
                sample_rate = rate
                output.setframerate(rate)

            chapter["start"] = round(sample_count / rate, 4)
            pcm = (np.clip(samples, -1, 1) * 32767).astype("<i2")
            output.writeframes(pcm.tobytes())
            sample_count += len(samples)
            chapter["end"] = round(sample_count / rate, 4)

            # Internal sentence pause (250 ms)
            silence = int(rate * 0.25)
            output.writeframes(b"\0\0" * silence)
            sample_count += silence

    temporary_mp3 = directory / "narration.tmp.mp3"
    subprocess.run(
        ["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", str(wav_path),
         "-af", "loudnorm=I=-19:TP=-1:LRA=11", "-ar", str(SAMPLE_RATE), "-ac", "1",
         "-codec:a", "libmp3lame", "-b:a", BITRATE_KBPS, str(temporary_mp3)],
        check=True
    )
    duration = audio_duration(temporary_mp3)
    if temporary_mp3.exists():
        if final_mp3.exists():
            final_mp3.unlink()
        temporary_mp3.replace(final_mp3)
    if wav_path.exists():
        wav_path.unlink()

    plan.update(
        timing="measured",
        durationSeconds=round(duration, 2),
        sourceHash=expected_hash,
        language="pt-BR",
        voice=voice,
        speed=speed,
    )
    chapters_file.write_text(json.dumps(plan, ensure_ascii=False, indent=2), encoding="utf-8")
    (directory / "narration.txt").write_text("\n".join(c["text"] for c in plan["chapters"]), encoding="utf-8")

    # Generate release notes
    release_notes = generate_release_notes(entry, plan, duration)
    (directory / "release_notes.md").write_text(release_notes, encoding="utf-8")

    elapsed = time.time() - t0
    rtf = round(duration / elapsed, 2) if elapsed > 0 else 0
    print(f"  [OK] {slug}: {duration:.1f}s de áudio em {elapsed:.1f}s ({rtf}x tempo real)", flush=True)
    return plan


def publish_release(entry: dict[str, Any], directory: Path) -> bool:
    """Publish the article MP3 and <slug>.chapters.json as a GitHub Release using `gh` CLI."""
    slug = entry["slug"]
    title = entry.get("title", slug)
    tag = f"tts-{slug}"
    mp3 = directory / f"{slug}.mp3"
    chapters = directory / "chapters.json"
    release_chapters = directory / f"{slug}.chapters.json"
    notes_file = directory / "release_notes.md"

    if not mp3.is_file() or not chapters.is_file():
        print(f"  [ERROR] Arquivos ausentes para release de {slug}")
        return False

    plan = json.loads(chapters.read_text(encoding="utf-8"))
    duration = float(plan.get("durationSeconds") or audio_duration(mp3))
    notes_file.write_text(generate_release_notes(entry, plan, duration), encoding="utf-8")
    shutil.copy2(chapters, release_chapters)

    release_title = f"Azure AI-200 Áudio — {title}"
    exists_res = subprocess.run(["gh", "release", "view", tag], capture_output=True, text=True)

    if exists_res.returncode == 0:
        print(f"  [PUBLISH] Atualizando release existente {tag}...", flush=True)
        upload_res = subprocess.run(
            ["gh", "release", "upload", tag, str(mp3), str(release_chapters), "--clobber"],
            capture_output=True, text=True
        )
        if upload_res.returncode != 0:
            print(f"  [FAILED] Falha ao enviar assets para {tag}: {upload_res.stderr.strip()}", flush=True)
            return False
        edit_res = subprocess.run(
            ["gh", "release", "edit", tag, "--title", release_title, "--notes-file", str(notes_file)],
            capture_output=True, text=True
        )
        if edit_res.returncode == 0:
            print(f"  [SUCCESS] Release {tag} atualizada com sucesso!")
            return True
        else:
            print(f"  [FAILED] Falha ao atualizar metadados de {tag}: {edit_res.stderr.strip()}", flush=True)
            return False
    else:
        print(f"  [PUBLISH] Criando release {tag}...", flush=True)
        create_res = subprocess.run(
            ["gh", "release", "create", tag, str(mp3), str(release_chapters),
             "--target", "main", "--title", release_title, "--notes-file", str(notes_file), "--latest=false"],
            capture_output=True, text=True
        )
        if create_res.returncode == 0:
            print(f"  [SUCCESS] Release {tag} criada com sucesso!")
            return True
        else:
            print(f"  [FAILED] Falha ao criar release {tag}: {create_res.stderr.strip()}", flush=True)
            return False


def main():
    parser = argparse.ArgumentParser(description="Local Kokoro Dora synthesis & release for Azure AI-200")
    parser.add_argument("--catalog", default=str(REPO_ROOT / "dist" / "data" / "catalog.json"))
    parser.add_argument("--slug", default="all", help="Slug to synthesize or 'all'")
    parser.add_argument("--output-dir", default=str(REPO_ROOT / "tools" / "tts" / "output"))
    parser.add_argument("--model", default=str(DEFAULT_MODEL))
    parser.add_argument("--voices", default=str(DEFAULT_VOICES))
    parser.add_argument("--publish", action="store_true", help="Publish each synthesized article to GitHub Releases")
    parser.add_argument("--publish-only", action="store_true", help="Only publish already synthesized articles to GitHub Releases")
    parser.add_argument("--skip-missing", action="store_true", help="Skip un-synthesized entries during --publish-only")
    parser.add_argument("--copy-to-dist", action="store_true", help="Copy synthesized audio to dist/audio/ for site player")
    parser.add_argument("--force", action="store_true", help="Force re-synthesis even if cached")
    args = parser.parse_args()

    ensure_environment()

    catalog_path = Path(args.catalog)
    if not catalog_path.is_file():
        print(f"Erro: Catálogo não encontrado em {catalog_path}. Execute 'npm run build' primeiro.")
        return 1

    catalog = json.loads(catalog_path.read_text(encoding="utf-8"))
    selected = [e for e in catalog if args.slug == "all" or e.get("slug") == args.slug]
    if not selected:
        print(f"Erro: Nenhum artigo encontrado para o slug '{args.slug}'.")
        return 1

    print(f"Iniciando processo para {len(selected)} artigo(s)...", flush=True)

    engine = None
    if not args.publish_only:
        import espeakng_loader
        from kokoro_onnx import Kokoro
        from kokoro_onnx.config import EspeakConfig

        espeakng_loader.make_library_available()
        config = EspeakConfig(
            lib_path=espeakng_loader.get_library_path(),
            data_path=str(ESPEAK_DATA_DIR),
        )
        print("Inicializando Kokoro ONNX com EspeakConfig...", flush=True)
        engine = Kokoro(args.model, args.voices, espeak_config=config)
        print("Kokoro pronto!", flush=True)

    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    dist_audio_dir = REPO_ROOT / "dist" / "audio"
    if args.copy_to_dist:
        dist_audio_dir.mkdir(parents=True, exist_ok=True)

    total_duration = 0.0
    start_all = time.time()
    failures = 0
    published = 0
    skipped = 0

    for idx, entry in enumerate(selected, 1):
        slug = entry["slug"]
        slug_dir = output_dir / slug
        mp3_file = slug_dir / f"{slug}.mp3"
        chapters_file = slug_dir / "chapters.json"

        if args.publish_only and args.skip_missing and (not mp3_file.is_file() or not chapters_file.is_file()):
            skipped += 1
            continue

        print(f"\n[{idx}/{len(selected)}] Processando: {slug} ({entry.get('title', '')})", flush=True)
        try:
            if not args.publish_only:
                plan = synthesize_entry(entry, engine, output_dir, DEFAULT_VOICE, DEFAULT_SPEED, force=args.force)
                total_duration += plan.get("durationSeconds", 0.0)
            else:
                from kokoro_release import verify_entry
                verified = verify_entry(entry, output_dir, DEFAULT_VOICE, DEFAULT_SPEED)
                total_duration += verified["durationSeconds"]

            if args.copy_to_dist:
                slug_dist = dist_audio_dir / slug
                slug_dist.mkdir(parents=True, exist_ok=True)
                shutil.copy2(mp3_file, slug_dist / f"{slug}.mp3")
                shutil.copy2(chapters_file, slug_dist / "chapters.json")

            if args.publish or args.publish_only:
                ok = publish_release(entry, slug_dir)
                if ok:
                    published += 1
                else:
                    failures += 1

        except Exception as e:
            failures += 1
            print(f"  [ERROR] Falha ao processar {slug}: {e}", file=sys.stderr)
            import traceback
            traceback.print_exc()

    if not args.publish_only:
        print("\nExecutando verificação final via kokoro_release.py...", flush=True)
        verify_cmd = [
            sys.executable, str(REPO_ROOT / "tools" / "tts" / "kokoro_release.py"),
            "verify", "--catalog", str(catalog_path),
            "--slug", args.slug, "--output-dir", str(output_dir),
        ]
        verify_res = subprocess.run(verify_cmd, text=True)
        if verify_res.returncode != 0:
            failures += 1
        elif args.copy_to_dist and (output_dir / "manifest.json").is_file():
            shutil.copy2(output_dir / "manifest.json", dist_audio_dir / "manifest.json")

    total_time = time.time() - start_all
    print("\n" + "=" * 60)
    print(f"Concluído! {len(selected) - skipped} artigos processados (pulados: {skipped}, falhas: {failures}).")
    if args.publish or args.publish_only:
        print(f"Releases publicadas/atualizadas: {published}")
    print(f"Áudio total verificado: {total_duration/60:.1f} minutos ({total_duration:.1f}s)")
    print(f"Tempo decorrido: {total_time/60:.1f} minutos ({total_time:.1f}s)")
    print("=" * 60)

    return 1 if failures > 0 else 0


if __name__ == "__main__":
    sys.exit(main())
