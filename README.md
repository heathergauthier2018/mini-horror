# Whispers in the Dark

A short psychological horror choose-your-own-adventure built with Python and Pygame.

## Run locally
```bash
pip install pygame pyttsx3
python main.py
```

## Structure
- `main.py` — game engine
- `story.json` — narrative structure
- `assets/images` — background images
- `assets/audio` — background music & SFX

# Whispers in the Dark (Python + Pygame)

A short, choice-driven **psychological horror** game built with **Python** and **Pygame**.  
Features background images, ambient music/SFX, and optional **text-to-speech narration** (offline via `pyttsx3`).

https://github.com/heathergauthier2018/mini-horror

---

## 🧰 Requirements
- Python 3.10+ (3.11 recommended)
- Windows/Mac/Linux

```bash
python -m venv .venv
# Windows
. .venv/Scripts/activate
# macOS/Linux
# source .venv/bin/activate

pip install -r requirements.txt
python -m pygame.examples.aliens  # (optional) sanity check pygame works
python main.py
