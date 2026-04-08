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


def parse_args():
    parser = argparse.ArgumentParser(description="Specify language to learn.")
    parser.add_argument(
        "-l", "--lang",
        required=True,
        help="Language name or code (e.g., German/de, Russian/ru, Chinese/zh)",
    )
    parser.add_argument(
        "-n", "--no-save",
        action="store_true",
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
    return parser.parse_args()


def load_words(canon_name: str, data_dir: Path) -> tuple[list[dict], Path]:
    lang_slug = canon_name.lower()
    words_csv = data_dir / f"{lang_slug}_words.csv"
    saved_csv = data_dir / f"saved_{lang_slug}_words.csv"

    if not words_csv.exists():
        print(f"Missing CSV for {canon_name}: {words_csv}", file=sys.stderr)
        sys.exit(2)

    try:
        word_data = pd.read_csv(saved_csv)
    except FileNotFoundError:
        word_data = pd.read_csv(words_csv)

    required_cols = {canon_name, "English"}
    missing = required_cols - set(word_data.columns)
    if missing:
        print(f"CSV missing required columns {missing}. Found: {list(word_data.columns)}", file=sys.stderr)
        sys.exit(2)

    words = word_data.to_dict(orient="records")
    if not words:
        print("No rows in CSV.", file=sys.stderr)
        sys.exit(2)

    return words, saved_csv


class FlashcardApp:
    def __init__(self, window: Tk, words: list[dict], canon_name: str, locale: str,
                 saved_csv: Path, rate: int, interval: int, no_save: bool):
        self.window = window
        self.words = words
        self.canon_name = canon_name
        self.saved_csv = saved_csv
        self.rate = rate
        self.interval = interval
        self.no_save = no_save

        self.to_learn = pd.DataFrame(columns=[canon_name, "English"])
        self.current = self.words.pop()
        self.next_timer = None

        self.target_voices = Voices.voice_pool(locale)
        self.en_voices = Voices.voice_pool("en")

        if not self.target_voices:
            print(f"Warning: no voices available for {canon_name} ({locale}). Front-side audio will be skipped.", file=sys.stderr)
        if not self.en_voices:
            print("Warning: no English voices available; back-of-card audio will be skipped.", file=sys.stderr)

        self._build_ui()

    def _build_ui(self):
        self.window.title("flashy")
        self.window.config(bg=BACKGROUND_COLOR, padx=50, pady=50, width=900, height=900)

        self.card_back = PhotoImage(file="images/card_back.png")
        self.card_front = PhotoImage(file="images/card_front.png")
        right_img = PhotoImage(file="images/right.png")
        wrong_img = PhotoImage(file="images/wrong.png")

        self.card_canvas = Canvas(width=800, height=576, bg=BACKGROUND_COLOR, border=0, highlightthickness=0)
        self.canvas_image = self.card_canvas.create_image(400, 263, image=self.card_front)
        self.canvas_lang_text = self.card_canvas.create_text(400, 150, text="", font=("Ariel", 40, "italic"), fill="black")
        self.canvas_word_text = self.card_canvas.create_text(400, 263, text="", font=("Ariel", 60, "bold"), fill="black")
        self.card_canvas.grid(column=0, row=0, columnspan=2)

        self.right_button = Button(image=right_img, bg=BACKGROUND_COLOR, activebackground=BACKGROUND_COLOR,
                                   bd=0, relief="flat", highlightthickness=0, command=self.on_click_right)
        self.right_button.image = right_img
        self.right_button.grid(column=1, row=1)

        self.wrong_button = Button(image=wrong_img, bg=BACKGROUND_COLOR, activebackground=BACKGROUND_COLOR,
                                   bd=0, relief="flat", highlightthickness=0, command=self.on_click_wrong)
        self.wrong_button.image = wrong_img
        self.wrong_button.grid(column=0, row=1)

    def say_with_pool(self, text: str, pool: list):
        if not pool:
            return
        voice = choice(pool)
        voice_name = voice.get("say") or voice.get("name")
        try:
            Popen(["/usr/bin/say", "-r", str(self.rate), "-v", str(voice_name), str(text)])
        except FileNotFoundError:
            pass

    def show_front(self):
        self.card_canvas.itemconfig(self.canvas_image, image=self.card_front)
        self.card_canvas.itemconfig(self.canvas_lang_text, text=self.canon_name)
        self.card_canvas.itemconfig(self.canvas_word_text, text=self.current[self.canon_name])
        self.say_with_pool(self.current[self.canon_name], self.target_voices)

    def show_back(self):
        self.card_canvas.itemconfig(self.canvas_image, image=self.card_back)
        self.card_canvas.itemconfig(self.canvas_lang_text, text="English")
        self.card_canvas.itemconfig(self.canvas_word_text, text=self.current["English"])
        self.say_with_pool(self.current["English"], self.en_voices)

    def add_to_unknown(self, entry: dict):
        self.to_learn = pd.concat([self.to_learn, pd.DataFrame([entry])], ignore_index=True)
        self.to_learn.to_csv(self.saved_csv, index=False)
        print(f"Added {entry}")

    def done(self):
        self.right_button.config(state="disabled")
        self.wrong_button.config(state="disabled")
        self.card_canvas.itemconfig(self.canvas_image, image=self.card_front)
        self.card_canvas.itemconfig(self.canvas_lang_text, text="All done!")
        self.card_canvas.itemconfig(self.canvas_word_text, text="No more cards.")
        try:
            messagebox.showinfo("Finished", "You've gone through all available cards.")
        except Exception:
            pass

    def next_word(self):
        self.show_front()
        self.next_timer = self.window.after(self.interval, self.flip_wrong)

    def flip_wrong(self):
        self.show_back()
        if not self.no_save:
            self.add_to_unknown(self.current)
        nxt = self.words.pop() if self.words else None
        if nxt is None:
            self.done()
            return
        self.current = nxt
        self.next_timer = self.window.after(2000, self.next_word)

    def on_click_wrong(self):
        if self.next_timer is not None:
            self.window.after_cancel(self.next_timer)
        self.flip_wrong()

    def on_click_right(self):
        if self.next_timer is not None:
            self.window.after_cancel(self.next_timer)
        nxt = self.words.pop() if self.words else None
        if nxt is None:
            self.done()
            return
        self.current = nxt
        self.next_word()

    def start(self):
        self.next_timer = self.window.after(1, self.next_word)
        self.window.mainloop()


def main():
    args = parse_args()
    interval = int(args.interval) * 1000
    rate = int(args.rate)

    try:
        canon_name, locale = Voices.resolve(args.lang)
    except KeyError as e:
        print(str(e), file=sys.stderr)
        supported = ", ".join(sorted({name for name in Voices._CANONICAL.values()}))
        print(f"Supported: {supported}", file=sys.stderr)
        sys.exit(2)

    words, saved_csv = load_words(canon_name, Path("data"))
    shuffle(words)

    window = Tk()
    app = FlashcardApp(
        window=window,
        words=words,
        canon_name=canon_name,
        locale=locale,
        saved_csv=saved_csv,
        rate=rate,
        interval=interval,
        no_save=args.no_save,
    )
    app.start()


if __name__ == "__main__":
    main()
