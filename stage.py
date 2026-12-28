"""Build a clean local source directory for Vercel FastAPI detection."""

from pathlib import Path
import shutil

root = Path(__file__).resolve().parent
out = root.parent / "HaterNews-Vercel"
out.mkdir(exist_ok=True)
for f in (
    "app.py",
    "engine.py",
    "legacy.py",
    "models.py",
    "ranking.py",
    "selector.py",
    "discovery.py",
    "removed.json",
    "pitches.json",
):
    shutil.copyfile(root / f, out / f)
for d in ("web", "model_assets"):
    shutil.copytree(root / d, out / d, dirs_exist_ok=True)
shutil.copyfile(root / "runtime.txt", out / "requirements.txt")
(out / ".python-version").write_text("3.12\n")
(out / ".vercelignore").write_text(".env*\n__pycache__/\n.venv/\n*.pyc\n")
print(sum(p.stat().st_size for p in out.rglob("*") if p.is_file()) / 1e6, "MB sources")
(out / "vercel.json").write_text('{"framework":"fastapi","regions":["iad1"]}\n')
