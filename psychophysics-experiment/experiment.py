#!/usr/bin/env python3
"""
╔══════════════════════════════════════════════════════════════════════╗
║         PSYCHOPHYSICS EXPERIMENT — AI vs. Real Image Detection      ║
║                                                                      ║
║  A 4-state trial loop built as a Tkinter state machine:              ║
║    State 1: Fixation Cross  (+)                                      ║
║    State 2: Stimulus Display (image + Type-1 response)               ║
║    State 3: Reaction Capture (key press → RT logged)                 ║
║    State 4: Confidence Rating (Type-2 response via buttons)          ║
║                                                                      ║
║  Logs:  trial, image_id, ground_truth, response, accuracy,           ║
║         reaction_time_ms, confidence                                  ║
╚══════════════════════════════════════════════════════════════════════╝

Usage:
    python experiment.py                        # Demo mode (generated stimuli)
    python experiment.py --images ./images      # Real images mode
    python experiment.py --help                 # All options

Image folder structure (for --images mode):
    images/
    ├── real/       ← Put real photographs here (jpg/png)
    └── ai/         ← Put AI-generated images here (jpg/png)
"""

import tkinter as tk
from tkinter import font as tkfont
import time
import csv
import random
import os
import sys
import argparse
from pathlib import Path
from datetime import datetime

# ---------------------------------------------------------------------------
#  Pillow is optional: needed only for real images. Demo mode works without it.
# ---------------------------------------------------------------------------
try:
    from PIL import Image, ImageTk, ImageDraw, ImageFont, ImageFilter
    HAS_PIL = True
except ImportError:
    HAS_PIL = False


# ═══════════════════════════════════════════════════════════════════════════
#  CONFIGURATION
# ═══════════════════════════════════════════════════════════════════════════

# Timing (milliseconds)
FIXATION_DURATION_MS = 500       # How long the "+" is shown
IMAGE_DISPLAY_SIZE = (512, 512)  # Resize all stimuli to this (w, h)

# Key bindings for Type-1 (detection) response
KEY_FAKE = "f"   # Press F → participant thinks image is AI-generated
KEY_REAL = "j"   # Press J → participant thinks image is Real

# Visual theme — dark lab-friendly palette
BG_COLOR         = "#0d0d0d"
FG_COLOR         = "#e0e0e0"
ACCENT_COLOR     = "#6c63ff"
ACCENT_HOVER     = "#8b83ff"
CARD_BG          = "#1a1a2e"
BUTTON_BG        = "#16213e"
BUTTON_ACTIVE_BG = "#0f3460"
CONFIDENCE_COLORS = ["#e94560", "#e07c3e", "#53a653", "#2eb872"]
FIXATION_COLOR   = "#ffffff"

# Demo mode settings
DEMO_NUM_TRIALS = 10  # Number of synthetic trials when no images provided


# ═══════════════════════════════════════════════════════════════════════════
#  DATA PREPARATION
# ═══════════════════════════════════════════════════════════════════════════

def load_image_list(image_dir: str) -> list[dict]:
    """
    Scan `image_dir/real/` and `image_dir/ai/` for images.
    Returns a list of dicts: [{"path": ..., "ground_truth": "real"|"ai", "id": ...}, ...]
    """
    supported = {".jpg", ".jpeg", ".png", ".bmp", ".tiff", ".webp"}
    stimuli = []

    for label, subfolder in [("real", "real"), ("ai", "ai")]:
        folder = Path(image_dir) / subfolder
        if not folder.is_dir():
            print(f"⚠  Subfolder not found: {folder}")
            continue
        for f in sorted(folder.iterdir()):
            if f.suffix.lower() in supported:
                stimuli.append({
                    "path": str(f),
                    "ground_truth": label,
                    "id": f.stem,
                })

    if not stimuli:
        raise FileNotFoundError(
            f"No images found in {image_dir}/real/ or {image_dir}/ai/.\n"
            "Place .jpg/.png files in those subfolders, or run without --images for demo mode."
        )

    random.shuffle(stimuli)
    return stimuli


def generate_demo_stimuli(n: int = DEMO_NUM_TRIALS) -> list[dict]:
    """
    Create synthetic coloured rectangle stimuli so the experiment can run
    without any real image files.  Requires Pillow.
    """
    if not HAS_PIL:
        # Fallback: text-only demo (no images at all)
        stimuli = []
        for i in range(n):
            gt = random.choice(["real", "ai"])
            stimuli.append({
                "path": None,
                "ground_truth": gt,
                "id": f"demo_{i+1:03d}_{gt}",
            })
        random.shuffle(stimuli)
        return stimuli

    stimuli = []
    for i in range(n):
        gt = random.choice(["real", "ai"])
        # Create a visually distinct synthetic image
        img = Image.new("RGB", IMAGE_DISPLAY_SIZE)
        draw = ImageDraw.Draw(img)

        if gt == "real":
            # "Real" stimuli: cool-toned gradient with circles
            for y in range(IMAGE_DISPLAY_SIZE[1]):
                ratio = y / IMAGE_DISPLAY_SIZE[1]
                r = int(30 + 40 * ratio)
                g = int(80 + 60 * ratio)
                b = int(140 + 80 * (1 - ratio))
                draw.line([(0, y), (IMAGE_DISPLAY_SIZE[0], y)], fill=(r, g, b))
            for _ in range(random.randint(3, 8)):
                cx = random.randint(50, IMAGE_DISPLAY_SIZE[0] - 50)
                cy = random.randint(50, IMAGE_DISPLAY_SIZE[1] - 50)
                radius = random.randint(20, 80)
                color = (
                    random.randint(100, 200),
                    random.randint(150, 255),
                    random.randint(180, 255),
                )
                draw.ellipse(
                    [cx - radius, cy - radius, cx + radius, cy + radius],
                    fill=color, outline=(255, 255, 255),
                )
            # Label for demo clarity
            try:
                label_font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 28)
            except (OSError, IOError):
                label_font = ImageFont.load_default()
            draw.text((20, 20), f"REAL #{i+1}", fill=(255, 255, 255), font=label_font)
        else:
            # "AI" stimuli: warm-toned gradient with rectangles
            for y in range(IMAGE_DISPLAY_SIZE[1]):
                ratio = y / IMAGE_DISPLAY_SIZE[1]
                r = int(160 + 80 * (1 - ratio))
                g = int(50 + 60 * ratio)
                b = int(80 + 40 * ratio)
                draw.line([(0, y), (IMAGE_DISPLAY_SIZE[0], y)], fill=(r, g, b))
            for _ in range(random.randint(3, 8)):
                x1 = random.randint(30, IMAGE_DISPLAY_SIZE[0] - 100)
                y1 = random.randint(30, IMAGE_DISPLAY_SIZE[1] - 100)
                w = random.randint(40, 120)
                h = random.randint(40, 120)
                color = (
                    random.randint(180, 255),
                    random.randint(80, 180),
                    random.randint(60, 150),
                )
                draw.rectangle([x1, y1, x1 + w, y1 + h], fill=color, outline=(255, 255, 255))
            try:
                label_font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 28)
            except (OSError, IOError):
                label_font = ImageFont.load_default()
            draw.text((20, 20), f"AI #{i+1}", fill=(255, 255, 255), font=label_font)

        # Apply slight blur for realism
        img = img.filter(ImageFilter.GaussianBlur(radius=1))

        stimuli.append({
            "path": None,
            "ground_truth": gt,
            "id": f"demo_{i+1:03d}_{gt}",
            "_pil_image": img,    # carry the PIL object in memory
        })

    random.shuffle(stimuli)
    return stimuli


# ═══════════════════════════════════════════════════════════════════════════
#  CSV LOGGER
# ═══════════════════════════════════════════════════════════════════════════

class CSVLogger:
    """Appends one row per trial to a timestamped CSV file."""

    FIELDNAMES = [
        "trial",
        "image_id",
        "ground_truth",
        "response",
        "accuracy",
        "reaction_time_ms",
        "confidence",
    ]

    def __init__(self, output_dir: str = "."):
        os.makedirs(output_dir, exist_ok=True)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        self.filepath = os.path.join(output_dir, f"results_{timestamp}.csv")
        # Write header
        with open(self.filepath, "w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=self.FIELDNAMES)
            writer.writeheader()
        print(f"📄 Logging results to: {self.filepath}")

    def log_trial(self, row: dict):
        with open(self.filepath, "a", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=self.FIELDNAMES)
            writer.writerow(row)


# ═══════════════════════════════════════════════════════════════════════════
#  MAIN EXPERIMENT APPLICATION
# ═══════════════════════════════════════════════════════════════════════════

class ExperimentApp:
    """
    A Tkinter state machine that cycles through four screens per trial:
        1. Fixation cross  →  2. Stimulus  →  3. Reaction  →  4. Confidence
    """

    def __init__(self, root: tk.Tk, stimuli: list[dict], logger: CSVLogger,
                 participant_id: str = "P001"):
        self.root = root
        self.stimuli = stimuli          # mutable list — we pop from it
        self.logger = logger
        self.participant_id = participant_id

        # Trial state
        self.trial_number = 0
        self.total_trials = len(stimuli)
        self.current_stimulus = None
        self.start_time = 0.0
        self.response_key = None
        self.reaction_time_ms = 0.0

        # Tkinter references to keep images alive in memory
        self._photo_ref = None

        # ── Window setup ──────────────────────────────────────────────
        self.root.title("Psychophysics Experiment")
        self.root.configure(bg=BG_COLOR)
        self.root.attributes("-fullscreen", False)

        # Center the window at 800×700
        win_w, win_h = 800, 700
        screen_w = self.root.winfo_screenwidth()
        screen_h = self.root.winfo_screenheight()
        x = (screen_w - win_w) // 2
        y = (screen_h - win_h) // 2
        self.root.geometry(f"{win_w}x{win_h}+{x}+{y}")
        self.root.minsize(700, 600)
        self.root.resizable(True, True)

        # ESC to quit
        self.root.bind("<Escape>", lambda e: self._quit())

        # ── Fonts ─────────────────────────────────────────────────────
        self.font_fixation = tkfont.Font(family="Courier", size=72, weight="bold")
        self.font_title    = tkfont.Font(family="Helvetica", size=24, weight="bold")
        self.font_body     = tkfont.Font(family="Helvetica", size=16)
        self.font_small    = tkfont.Font(family="Helvetica", size=12)
        self.font_button   = tkfont.Font(family="Helvetica", size=18, weight="bold")
        self.font_key      = tkfont.Font(family="Courier", size=20, weight="bold")
        self.font_counter  = tkfont.Font(family="Helvetica", size=11)

        # ── Central canvas frame ──────────────────────────────────────
        self.container = tk.Frame(self.root, bg=BG_COLOR)
        self.container.pack(fill=tk.BOTH, expand=True)

        # ── Progress bar at top ───────────────────────────────────────
        self.progress_frame = tk.Frame(self.root, bg=CARD_BG, height=6)
        self.progress_frame.pack(fill=tk.X, side=tk.BOTTOM)
        self.progress_bar = tk.Frame(self.progress_frame, bg=ACCENT_COLOR, height=6)
        self.progress_bar.place(relx=0, rely=0, relwidth=0, relheight=1)

        # ── Start with instruction screen ─────────────────────────────
        self._show_instructions()

    # ───────────────────────────────────────────────────────────────────
    #  HELPER: clear the central container
    # ───────────────────────────────────────────────────────────────────

    def _clear(self):
        """Destroy all widgets inside the container."""
        for widget in self.container.winfo_children():
            widget.destroy()

    def _update_progress(self):
        """Update the thin progress bar at the bottom."""
        if self.total_trials > 0:
            frac = self.trial_number / self.total_trials
        else:
            frac = 0
        self.progress_bar.place(relx=0, rely=0, relwidth=frac, relheight=1)

    def _quit(self):
        self.root.destroy()

    # ───────────────────────────────────────────────────────────────────
    #  INSTRUCTION SCREEN  (shown once before trials begin)
    # ───────────────────────────────────────────────────────────────────

    def _show_instructions(self):
        self._clear()

        frame = tk.Frame(self.container, bg=BG_COLOR)
        frame.place(relx=0.5, rely=0.5, anchor="center")

        tk.Label(
            frame, text="🧠  AI vs. Real  🧠", font=self.font_title,
            bg=BG_COLOR, fg=ACCENT_COLOR,
        ).pack(pady=(0, 20))

        instructions = (
            "You will see a series of images.\n"
            "For each image, decide as quickly as possible:\n\n"
            f"   Press  [ {KEY_FAKE.upper()} ]  if you think it is  AI-GENERATED\n"
            f"   Press  [ {KEY_REAL.upper()} ]  if you think it is  REAL\n\n"
            "After each decision, rate your confidence (1–4).\n\n"
            f"Total trials: {self.total_trials}"
        )
        tk.Label(
            frame, text=instructions, font=self.font_body,
            bg=BG_COLOR, fg=FG_COLOR, justify="left",
        ).pack(pady=(0, 30))

        # Styled start button
        start_btn = tk.Button(
            frame, text="▶  Start Experiment", font=self.font_button,
            bg=ACCENT_COLOR, fg="#ffffff", activebackground=ACCENT_HOVER,
            activeforeground="#ffffff", relief="flat", cursor="hand2",
            padx=30, pady=12, bd=0,
            command=self._next_trial,
        )
        start_btn.pack()

        tk.Label(
            frame, text="Press  Esc  to quit at any time", font=self.font_small,
            bg=BG_COLOR, fg="#666666",
        ).pack(pady=(20, 0))

    # ───────────────────────────────────────────────────────────────────
    #  TRIAL CONTROLLER
    # ───────────────────────────────────────────────────────────────────

    def _next_trial(self):
        """Pop the next stimulus and start the fixation cross."""
        if not self.stimuli:
            self._show_thank_you()
            return

        self.current_stimulus = self.stimuli.pop(0)
        self.trial_number += 1
        self._update_progress()
        self._state1_fixation()

    # ───────────────────────────────────────────────────────────────────
    #  STATE 1 — FIXATION CROSS
    # ───────────────────────────────────────────────────────────────────

    def _state1_fixation(self):
        self._clear()

        # Trial counter in top-right
        counter = tk.Label(
            self.container,
            text=f"Trial {self.trial_number} / {self.total_trials}",
            font=self.font_counter, bg=BG_COLOR, fg="#555555",
        )
        counter.place(relx=0.98, rely=0.02, anchor="ne")

        # Central fixation cross
        tk.Label(
            self.container, text="+", font=self.font_fixation,
            bg=BG_COLOR, fg=FIXATION_COLOR,
        ).place(relx=0.5, rely=0.5, anchor="center")

        # Auto-advance after fixation duration
        self.root.after(FIXATION_DURATION_MS, self._state2_stimulus)

    # ───────────────────────────────────────────────────────────────────
    #  STATE 2 — STIMULUS (image display + wait for key)
    # ───────────────────────────────────────────────────────────────────

    def _state2_stimulus(self):
        self._clear()

        # Trial counter
        counter = tk.Label(
            self.container,
            text=f"Trial {self.trial_number} / {self.total_trials}",
            font=self.font_counter, bg=BG_COLOR, fg="#555555",
        )
        counter.place(relx=0.98, rely=0.02, anchor="ne")

        # ── Load or create image ──
        stim = self.current_stimulus
        photo = None

        if HAS_PIL:
            if "_pil_image" in stim and stim["_pil_image"] is not None:
                # Demo mode — use in-memory PIL image
                pil_img = stim["_pil_image"]
            elif stim["path"] is not None:
                # Real image from disk
                pil_img = Image.open(stim["path"])
                pil_img = pil_img.resize(IMAGE_DISPLAY_SIZE, Image.LANCZOS)
            else:
                pil_img = None

            if pil_img is not None:
                pil_img = pil_img.resize(IMAGE_DISPLAY_SIZE, Image.LANCZOS)
                photo = ImageTk.PhotoImage(pil_img)

        # Display image or text fallback
        if photo is not None:
            self._photo_ref = photo  # prevent GC
            img_label = tk.Label(
                self.container, image=photo, bg=BG_COLOR,
                highlightthickness=2, highlightbackground=ACCENT_COLOR,
            )
            img_label.place(relx=0.5, rely=0.45, anchor="center")
        else:
            # Text-only fallback when Pillow is unavailable
            fallback_text = f"[ Stimulus: {stim['id']} ]"
            tk.Label(
                self.container, text=fallback_text, font=self.font_title,
                bg=CARD_BG, fg=FG_COLOR, padx=40, pady=60,
                relief="ridge", bd=2,
            ).place(relx=0.5, rely=0.45, anchor="center")

        # Key instruction
        key_frame = tk.Frame(self.container, bg=BG_COLOR)
        key_frame.place(relx=0.5, rely=0.88, anchor="center")

        tk.Label(
            key_frame,
            text=f"[ {KEY_FAKE.upper()} ]  Fake     ·     [ {KEY_REAL.upper()} ]  Real",
            font=self.font_key, bg=BG_COLOR, fg=ACCENT_COLOR,
        ).pack()

        # Start the clock and listen for a key press
        self.start_time = time.perf_counter()
        self.root.bind("<Key>", self._state3_reaction)

    # ───────────────────────────────────────────────────────────────────
    #  STATE 3 — REACTION (key press captured → compute RT)
    # ───────────────────────────────────────────────────────────────────

    def _state3_reaction(self, event):
        key = event.char.lower()

        # Only accept valid keys
        if key not in (KEY_FAKE, KEY_REAL):
            return  # ignore irrelevant keys

        # Immediately unbind to prevent double presses
        self.root.unbind("<Key>")

        # Record reaction time
        self.reaction_time_ms = round((time.perf_counter() - self.start_time) * 1000, 2)
        self.response_key = key

        # Brief visual feedback flash (50 ms)
        self._clear()
        feedback_color = "#1b4332" if key == KEY_REAL else "#4a1525"
        response_text = "REAL" if key == KEY_REAL else "FAKE"
        tk.Label(
            self.container, text=f"  {response_text}  ",
            font=self.font_title, bg=feedback_color, fg=FG_COLOR,
        ).place(relx=0.5, rely=0.5, anchor="center")

        # Advance to confidence rating after a short flash
        self.root.after(200, self._state4_confidence)

    # ───────────────────────────────────────────────────────────────────
    #  STATE 4 — CONFIDENCE RATING (Type-2 response)
    # ───────────────────────────────────────────────────────────────────

    def _state4_confidence(self):
        self._clear()

        frame = tk.Frame(self.container, bg=BG_COLOR)
        frame.place(relx=0.5, rely=0.5, anchor="center")

        tk.Label(
            frame, text="How confident are you?", font=self.font_title,
            bg=BG_COLOR, fg=FG_COLOR,
        ).pack(pady=(0, 10))

        # Show what they answered
        response_label = "REAL" if self.response_key == KEY_REAL else "FAKE"
        tk.Label(
            frame,
            text=f"You answered:  {response_label}   ·   RT: {self.reaction_time_ms:.0f} ms",
            font=self.font_small, bg=BG_COLOR, fg="#888888",
        ).pack(pady=(0, 25))

        # Confidence scale labels
        scale_frame = tk.Frame(frame, bg=BG_COLOR)
        scale_frame.pack()

        tk.Label(
            scale_frame, text="Guessing", font=self.font_small,
            bg=BG_COLOR, fg="#666666",
        ).grid(row=0, column=0, padx=(0, 10))

        button_labels = ["1", "2", "3", "4"]
        confidence_descriptions = ["Guess", "Low", "Medium", "High"]

        for i, (label, desc) in enumerate(zip(button_labels, confidence_descriptions)):
            color = CONFIDENCE_COLORS[i]
            btn = tk.Button(
                scale_frame, text=f" {label} ", font=self.font_button,
                bg=color, fg="#ffffff", activebackground=color,
                activeforeground="#ffffff", relief="flat", cursor="hand2",
                width=4, height=1, bd=0,
                command=lambda c=int(label): self._record_and_advance(c),
            )
            btn.grid(row=0, column=i + 1, padx=6, pady=5)

            tk.Label(
                scale_frame, text=desc, font=self.font_small,
                bg=BG_COLOR, fg="#888888",
            ).grid(row=1, column=i + 1)

        tk.Label(
            scale_frame, text="Certain", font=self.font_small,
            bg=BG_COLOR, fg="#666666",
        ).grid(row=0, column=len(button_labels) + 1, padx=(10, 0))

        # Also bind keyboard 1-4 for speed
        self.root.bind("<Key>", self._confidence_key_handler)

    def _confidence_key_handler(self, event):
        """Allow pressing 1-4 on keyboard for confidence rating."""
        if event.char in ("1", "2", "3", "4"):
            self.root.unbind("<Key>")
            self._record_and_advance(int(event.char))

    # ───────────────────────────────────────────────────────────────────
    #  RECORD TRIAL DATA & ADVANCE
    # ───────────────────────────────────────────────────────────────────

    def _record_and_advance(self, confidence: int):
        """Log the completed trial to CSV and start the next one."""
        self.root.unbind("<Key>")

        stim = self.current_stimulus
        response = "ai" if self.response_key == KEY_FAKE else "real"
        accuracy = 1 if response == stim["ground_truth"] else 0

        self.logger.log_trial({
            "trial": self.trial_number,
            "image_id": stim["id"],
            "ground_truth": stim["ground_truth"],
            "response": response,
            "accuracy": accuracy,
            "reaction_time_ms": self.reaction_time_ms,
            "confidence": confidence,
        })

        # Move to next trial (or end)
        self._next_trial()

    # ───────────────────────────────────────────────────────────────────
    #  THANK-YOU / END SCREEN
    # ───────────────────────────────────────────────────────────────────

    def _show_thank_you(self):
        self._clear()
        self._update_progress()

        frame = tk.Frame(self.container, bg=BG_COLOR)
        frame.place(relx=0.5, rely=0.5, anchor="center")

        tk.Label(
            frame, text="✓  Experiment Complete!", font=self.font_title,
            bg=BG_COLOR, fg="#2eb872",
        ).pack(pady=(0, 15))

        tk.Label(
            frame,
            text=f"You completed {self.total_trials} trials.\n"
                 f"Results saved to:\n{self.logger.filepath}",
            font=self.font_body, bg=BG_COLOR, fg=FG_COLOR, justify="center",
        ).pack(pady=(0, 30))

        quit_btn = tk.Button(
            frame, text="  Close  ", font=self.font_button,
            bg=ACCENT_COLOR, fg="#ffffff", activebackground=ACCENT_HOVER,
            relief="flat", cursor="hand2", padx=20, pady=8, bd=0,
            command=self._quit,
        )
        quit_btn.pack()


# ═══════════════════════════════════════════════════════════════════════════
#  CLI + MAIN
# ═══════════════════════════════════════════════════════════════════════════

def parse_args():
    parser = argparse.ArgumentParser(
        description="Run the AI vs. Real image detection psychophysics experiment.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Examples:\n"
            "  python experiment.py                        # Demo mode\n"
            "  python experiment.py --images ./images      # Use real images\n"
            "  python experiment.py --trials 20            # Demo with 20 trials\n"
            "  python experiment.py --participant P042     # Set participant ID\n"
            "  python experiment.py --output ./data        # Custom output dir\n"
        ),
    )
    parser.add_argument(
        "--images", type=str, default=None,
        help="Path to image directory (must contain real/ and ai/ subfolders). "
             "If omitted, runs in demo mode with synthetic stimuli.",
    )
    parser.add_argument(
        "--trials", type=int, default=DEMO_NUM_TRIALS,
        help=f"Number of demo trials (only used in demo mode). Default: {DEMO_NUM_TRIALS}",
    )
    parser.add_argument(
        "--participant", type=str, default="P001",
        help="Participant ID for the log file. Default: P001",
    )
    parser.add_argument(
        "--output", type=str, default="./data",
        help="Directory to save result CSV files. Default: ./data",
    )
    parser.add_argument(
        "--fixation-ms", type=int, default=FIXATION_DURATION_MS,
        help=f"Fixation cross duration in ms. Default: {FIXATION_DURATION_MS}",
    )
    parser.add_argument(
        "--seed", type=int, default=None,
        help="Random seed for reproducible trial order.",
    )
    return parser.parse_args()


def main():
    args = parse_args()

    # Apply settings
    global FIXATION_DURATION_MS
    FIXATION_DURATION_MS = args.fixation_ms

    if args.seed is not None:
        random.seed(args.seed)

    # Load or generate stimuli
    if args.images:
        print(f"📂 Loading images from: {args.images}")
        stimuli = load_image_list(args.images)
        print(f"   Found {len(stimuli)} images ({sum(1 for s in stimuli if s['ground_truth']=='real')} real, "
              f"{sum(1 for s in stimuli if s['ground_truth']=='ai')} AI)")
    else:
        print(f"🎮 Demo mode: generating {args.trials} synthetic trials")
        if not HAS_PIL:
            print("   ⚠  Pillow not installed — using text-only fallback stimuli")
        stimuli = generate_demo_stimuli(args.trials)

    # Initialize CSV logger
    logger = CSVLogger(output_dir=args.output)

    # Launch Tkinter
    root = tk.Tk()
    app = ExperimentApp(root, stimuli, logger, participant_id=args.participant)
    root.mainloop()

    print("🏁 Experiment finished.")


if __name__ == "__main__":
    main()
