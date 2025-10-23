# main.py
from random import shuffle, choice
from subprocess import Popen
from tkinter import Tk, PhotoImage, Canvas, Button, messagebox
from voices import Voices
import pandas as pd
import argparse
from pathlib import Path
import sys

BACKGROUND_COLOR = "#B1DDC6"

# ---------- CLI ----------
parser = argparse.ArgumentParser(description="Specify language to learn.")
parser.add_argument(
    "-l", "--lang",
    required=True,
    help="Language name or code (e.g., German/de, Russian/ru, Chinese/zh)",
)
parser.add_argument(
    "-n", "--no-save",
    action="store_true",          # ← tells argparse: this is a flag, not a value
    default=False,
    help="Do not save unknown words."
)
parser.add_argument(
    "-i", "--interval",
    required=False,
    default=3,
    help="Flashcard wait time in seconds."
)
parser.add_argument(
    "-r", "--rate",
    required=False,
    default=175,
    help="Words per minute speed."
)
args = parser.parse_args()

interval = int(args.interval) * 1000
rate = int(args.rate)

try:
    CANON_NAME, LOCALE = Voices.resolve(args.lang)  # e.g., ("German","de")
except KeyError as e:
    print(str(e), file=sys.stderr)
    supported = ", ".join(sorted({name for name in Voices._CANONICAL.values()}))
    print(f"Supported: {supported}", file=sys.stderr)
    sys.exit(2)

# ---------- Voice pools ----------
TARGET_VOICES = Voices.voice_pool(LOCALE)   # e.g., German
EN_VOICES     = Voices.voice_pool("en")     # English for the back side

if not TARGET_VOICES:
    print(f"Warning: no voices available for {CANON_NAME} ({LOCALE}). Front-side audio will be skipped.", file=sys.stderr)
if not EN_VOICES:
    print("Warning: no English voices available; back-of-card audio will be skipped.", file=sys.stderr)

# ---------- CSV paths ----------
lang_slug = CANON_NAME.lower()                             # "German" -> "german"
data_dir = Path("data")
words_csv = data_dir / f"{lang_slug}_words.csv"            # data/german_words.csv
saved_csv = data_dir / f"saved_{lang_slug}_words.csv"      # data/saved_german_words.csv

if not words_csv.exists():
    print(f"Missing CSV for {CANON_NAME}: {words_csv}", file=sys.stderr)
    sys.exit(2)

# Try saved first; else original
try:
    word_data = pd.read_csv(saved_csv)
except FileNotFoundError:
    word_data = pd.read_csv(words_csv)

# Validate required columns: <LanguageName> + English
required_cols = {CANON_NAME, "English"}
missing = required_cols - set(word_data.columns)
if missing:
    print(f"CSV missing required columns {missing}. Found: {list(word_data.columns)}", file=sys.stderr)
    sys.exit(2)

# Build deck
words = word_data.to_dict(orient="records")
if not words:
    print("No rows in CSV.", file=sys.stderr)
    sys.exit(2)
shuffle(words)
current = words.pop()
to_learn = pd.DataFrame(columns=[CANON_NAME, "English"])

# ---------- UI ----------
window = Tk()
window.title("flashy")
window.config(bg=BACKGROUND_COLOR, padx=50, pady=50, width=900, height=900)

card_back = PhotoImage(file="images/card_back.png")
card_front = PhotoImage(file="images/card_front.png")
right_img = PhotoImage(file="images/right.png")
wrong_img = PhotoImage(file="images/wrong.png")

card_canvas = Canvas(width=800, height=576, bg=BACKGROUND_COLOR, border=0, highlightthickness=0)
canvas_image = card_canvas.create_image(400, 263, image=card_front)
canvas_lang_text = card_canvas.create_text(400, 150, text="", font=("Ariel", 40, "italic"), fill="black")
canvas_word_text = card_canvas.create_text(400, 263, text="", font=("Ariel", 60, "bold"), fill="black")
card_canvas.grid(column=0, row=0, columnspan=2)

# def add_to_unknown(entry: dict):
#     global to_learn
#     to_learn = pd.concat([to_learn, pd.DataFrame([entry])], ignore_index=True)
#     to_learn.to_csv(saved_csv, index=False)
#     print(f"Added {entry}")

def say_with_pool(text: str, pool):
    if not pool:
        return
    voice = choice(pool)
    voice_name = voice.get("say") or voice.get("name")
    try:
        Popen(["/usr/bin/say", "-r", str(args.rate), "-v", str(voice_name), str(text)])
    except FileNotFoundError:
        # Not macOS or 'say' missing; silently skip audio.
        pass

def show_front():
    card_canvas.itemconfig(canvas_image, image=card_front)
    card_canvas.itemconfig(canvas_lang_text, text=CANON_NAME)
    card_canvas.itemconfig(canvas_word_text, text=current[CANON_NAME])
    say_with_pool(current[CANON_NAME], TARGET_VOICES)

def show_back():
    card_canvas.itemconfig(canvas_image, image=card_back)
    card_canvas.itemconfig(canvas_lang_text, text="English")
    card_canvas.itemconfig(canvas_word_text, text=current["English"])
    say_with_pool(current["English"], EN_VOICES)

def done():
    right_button.config(state="disabled")
    wrong_button.config(state="disabled")
    card_canvas.itemconfig(canvas_image, image=card_front)
    card_canvas.itemconfig(canvas_lang_text, text="All done!")
    card_canvas.itemconfig(canvas_word_text, text="No more cards.")
    try:
        messagebox.showinfo("Finished", "You’ve gone through all available cards.")
    except Exception:
        pass

def get_next_from_pool():
    return words.pop() if words else None

def next_word():
    global args
    show_front()
    return window.after(interval, flip_wrong)

def flip_wrong():
    global current, next_timer
    global args
    show_back()
    # if not args.no_save:
    #     add_to_unknown(current)
    nxt = get_next_from_pool()
    if nxt is None:
        done()
        return
    current = nxt
    next_timer = window.after(2000, next_word)

def on_click_wrong():
    global next_timer
    window.after_cancel(next_timer)
    flip_wrong()

def on_click_right():
    global current, next_timer
    window.after_cancel(next_timer)
    nxt = get_next_from_pool()
    if nxt is None:
        done()
        return
    current = nxt
    next_timer = next_word()

right_button = Button(image=right_img, bg=BACKGROUND_COLOR, activebackground=BACKGROUND_COLOR,
                      bd=0, relief="flat", highlightthickness=0, command=on_click_right)
right_button.grid(column=1, row=1)

wrong_button = Button(image=wrong_img, bg=BACKGROUND_COLOR, activebackground=BACKGROUND_COLOR,
                      bd=0, relief="flat", highlightthickness=0, command=on_click_wrong)
wrong_button.grid(column=0, row=1)

next_timer = window.after(1, next_word)
window.mainloop()