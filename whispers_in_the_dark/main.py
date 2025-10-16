import json, os, sys, threading
import pygame

# ---------- Config ----------
WIDTH, HEIGHT = 1000, 600
FONT_NAME = "arial"
FONT_SIZE_TEXT = 26
FONT_SIZE_CHOICE = 24
TYPE_SPEED = 28  # characters per second
TEXT_COLOR = (230, 230, 230)
CHOICE_COLOR = (220, 220, 220)
CHOICE_HOVER = (255, 255, 255)
BG_FILL = (10, 10, 14)
TEXT_BOX_BG = (0, 0, 0, 160)
VOICE_RATE = 140  # pyttsx3: lower = slower (creepier)
# ---------------------------

# Optional TTS (offline)
TTS_AVAILABLE = False
try:
    import pyttsx3
    TTS_AVAILABLE = True
except Exception:
    TTS_AVAILABLE = False

pygame.init()
try:
    pygame.mixer.init()
except Exception:
    pass

SCREEN = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Whispers in the Dark")
CLOCK = pygame.time.Clock()

def load_font(size):
    try:
        return pygame.font.SysFont(FONT_NAME, size)
    except Exception:
        return pygame.font.Font(None, size)

FONT_TEXT = load_font(FONT_SIZE_TEXT)
FONT_CHOICE = load_font(FONT_SIZE_CHOICE)

def safe_load_image(path):
    if not path or not os.path.exists(path):
        return None
    try:
        img = pygame.image.load(path).convert()
        return pygame.transform.scale(img, (WIDTH, HEIGHT))
    except Exception:
        return None

def safe_load_sound(path):
    if not path or not os.path.exists(path):
        return None
    try:
        return pygame.mixer.Sound(path)
    except Exception:
        return None

def play_music(path):
    if not path or not os.path.exists(path):
        return
    try:
        if not pygame.mixer.music.get_busy():
            pygame.mixer.music.load(path)
            pygame.mixer.music.play(-1)
    except Exception:
        pass

def speak_async(text):
    """Speak on a background thread to avoid blocking the game loop."""
    if not (TTS_AVAILABLE and text):
        return
    def _run():
        try:
            engine = pyttsx3.init()
            engine.setProperty("rate", VOICE_RATE)
            engine.setProperty("volume", 0.85)
            engine.say(text)
            engine.runAndWait()
        except Exception:
            pass
    threading.Thread(target=_run, daemon=True).start()

def wrap_lines(text, font, max_width):
    words = text.split()
    lines, cur = [], ""
    for w in words:
        test = (cur + " " + w).strip()
        if font.size(test)[0] <= max_width:
            cur = test
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines

def draw_text_box(surface, rect, rgba):
    box = pygame.Surface((rect.width, rect.height), pygame.SRCALPHA)
    box.fill(rgba)
    surface.blit(box, (rect.x, rect.y))

class ChoiceButton:
    def __init__(self, label, next_id, rect):
        self.label = label
        self.next_id = next_id
        self.rect = pygame.Rect(rect)

    def draw(self, surface, mouse_pos):
        hover = self.rect.collidepoint(mouse_pos)
        color = CHOICE_HOVER if hover else CHOICE_COLOR
        pygame.draw.rect(surface, (30, 30, 38), self.rect, border_radius=10)
        pygame.draw.rect(surface, (80, 80, 100), self.rect, 2, border_radius=10)
        txt = FONT_CHOICE.render(self.label, True, color)
        surface.blit(txt, (self.rect.centerx - txt.get_width() // 2,
                           self.rect.centery - txt.get_height() // 2))
        return hover

    def hit(self, pos):
        return self.rect.collidepoint(pos)

class Scene:
    def __init__(self, node):
        self.id = node["id"]
        self.text = node.get("text", "")
        self.image_path = node.get("image")
        self.music = node.get("music")
        self.sfx_path = node.get("sfx")
        self.narrate = bool(node.get("narrate", False))
        self.choices_raw = node.get("choices", [])

        self.image = safe_load_image(self.image_path)
        self.sfx = safe_load_sound(self.sfx_path)

        self.buttons = []
        self.text_rect = pygame.Rect(0, 0, 0, 0)
        self.revealed = 0
        self.accum = 0.0
        self.narrated_once = False

        self.layout()

    def layout(self):
        margin = 24
        choice_h = 52
        spacing = 14
        n = max(1, len(self.choices_raw))
        total_h = n * choice_h + (n - 1) * spacing
        top = HEIGHT - margin - total_h

        self.buttons = []
        for i, ch in enumerate(self.choices_raw):
            y = top + i * (choice_h + spacing)
            rect = (WIDTH * 0.08, y, WIDTH * 0.84, choice_h)
            self.buttons.append(ChoiceButton(ch["label"], ch["next"], rect))

        self.text_rect = pygame.Rect(int(WIDTH * 0.06), int(HEIGHT * 0.08),
                                     int(WIDTH * 0.88), int(HEIGHT * 0.42))

    def start_audio(self):
        play_music(self.music)
        if self.sfx:
            try:
                self.sfx.play()
            except Exception:
                pass

    def maybe_narrate(self):
        if self.narrate and self.text and not self.narrated_once:
            self.narrated_once = True
            speak_async(self.text)

    def update_and_draw(self, surface, dt, mouse_pos):
        # Background
        if self.image:
            surface.blit(self.image, (0, 0))
        else:
            surface.fill(BG_FILL)

        # Typewriter
        self.accum += dt
        step = int(self.accum * TYPE_SPEED)
        if step:
            self.revealed = min(len(self.text), self.revealed + step)
            self.accum -= step / TYPE_SPEED

        shown = self.text[:self.revealed]
        draw_text_box(surface, self.text_rect, TEXT_BOX_BG)
        lines = wrap_lines(shown, FONT_TEXT, self.text_rect.width - 20)
        y = self.text_rect.y + 14
        for line in lines:
            surf = FONT_TEXT.render(line, True, TEXT_COLOR)
            surface.blit(surf, (self.text_rect.x + 12, y))
            y += surf.get_height() + 6

        # Buttons
        for b in self.buttons:
            b.draw(surface, mouse_pos)

        # Narrate shortly after first draw
        if self.revealed > 0:
            self.maybe_narrate()

    def click(self, pos):
        for b in self.buttons:
            if b.hit(pos):
                return b.next_id
        return None

class Game:
    def __init__(self, story_path="story.json"):
        with open(story_path, "r", encoding="utf-8") as f:
            raw = json.load(f)
        self.nodes = {n["id"]: n for n in raw["nodes"]}
        self.current_id = raw["start"]
        self.scene = Scene(self.nodes[self.current_id])
        self.scene.start_audio()

    def goto(self, next_id):
        if next_id not in self.nodes:
            return
        self.current_id = next_id
        self.scene = Scene(self.nodes[self.current_id])
        self.scene.start_audio()

    def run(self):
        running = True
        while running:
            dt = CLOCK.tick(60) / 1000.0
            for e in pygame.event.get():
                if e.type == pygame.QUIT:
                    running = False
                elif e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE:
                    running = False
                elif e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
                    nid = self.scene.click(e.pos)
                    if nid:
                        self.goto(nid)

            mouse = pygame.mouse.get_pos()
            SCREEN.fill(BG_FILL)
            self.scene.update_and_draw(SCREEN, dt, mouse)
            pygame.display.flip()

        pygame.quit()
        sys.exit()

if __name__ == "__main__":
    Game().run()
