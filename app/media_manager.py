import shutil
import subprocess
import uuid
from pathlib import Path
from typing import Literal

# Configuration
UPLOAD_DIR = Path("uploads")
PUBLIC_BASE_URL = "/uploads"  # We will mount this in FastAPI later

OPTIMIZE_CONFIGS = {
    "gif_high": {"width": 1280, "fps": 15, "dither": "sierra2_4a"},
    "gif_medium": {"width": 960, "fps": 10, "dither": "bayer"},
    "gif_low": {"width": 640, "fps": 8, "dither": "none"},
}


def ensure_upload_dir() -> None:
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)


def check_ffmpeg() -> str:
    exe = shutil.which("ffmpeg")
    if not exe:
        raise RuntimeError(
            "ffmpeg not found on PATH.\n"
            "Install: winget install Gyan.FFmpeg (Windows) or brew install ffmpeg (Mac/Linux)"
        )
    return exe


def process_media_to_gif(
    input_path: str | Path,
    quality: Literal["high", "medium", "low"] = "medium",
) -> str:
    """
    Takes an input video/image, converts it to an optimized GIF,
    saves it to /uploads/<uuid>.gif, and returns the public URL.
    """
    ensure_upload_dir()
    ffmpeg = check_ffmpeg()
    
    src = Path(input_path)
    if not src.exists():
        raise FileNotFoundError(f"Input file not found: {src}")

    config = OPTIMIZE_CONFIGS[quality]
    width = config["width"]
    fps = config["fps"]
    dither = config["dither"]

    # Generate unique filename
    uid = uuid.uuid4().hex[:12]
    output_filename = f"{uid}.gif"
    output_path = UPLOAD_DIR / output_filename
    
    palette_path = UPLOAD_DIR / f"{uid}_palette.png"

    print(f"Processing '{src.name}' -> '{output_filename}' (Quality: {quality})...")

    # Pass 1: Palette Generation
    vf_gen = f"scale={width}:-1:flags=lanczos,fps={fps},palettegen=stats_mode=diff:max_colors=256"
    cmd_gen = [
        ffmpeg, "-y", "-i", str(src),
        "-vf", vf_gen,
        str(palette_path)
    ]
    
    try:
        subprocess.run(cmd_gen, check=True, capture_output=True)
        
        # Pass 2: Apply Palette
        vf_use = f"scale={width}:-1:flags=lanczos,fps={fps}"
        cmd_use = [
            ffmpeg, "-y", "-i", str(src), "-i", str(palette_path),
            "-lavfi", f"[0:v]{vf_use}[x];[x][1:v]paletteuse=dither={dither}:diff_mode=rectangle",
            "-loop", "0",
            str(output_path)
        ]
        subprocess.run(cmd_use, check=True, capture_output=True)
        
    finally:
        # Cleanup palette
        if palette_path.exists():
            palette_path.unlink()

    size_mb = output_path.stat().st_size / (1024 * 1024)
    print(f"✅ Saved: {output_path} ({size_mb:.2f} MB)")
    
    # Return the URL path relative to the web server root
    return f"{PUBLIC_BASE_URL}/{output_filename}"


def delete_media(url: str) -> bool:
    """Deletes the physical file given its public URL."""
    if not url.startswith(PUBLIC_BASE_URL):
        return False
        
    filename = url.split("/")[-1]
    filepath = UPLOAD_DIR / filename
    
    if filepath.exists():
        filepath.unlink()
        print(f"🗑️ Deleted media: {filepath}")
        return True
    return False