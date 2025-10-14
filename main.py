from random import shuffle, choice
from subprocess import run
from tkinter import Tk, PhotoImage, Canvas, Button
from voices import Voices
import pandas as pd

BACKGROUND_COLOR = "#B1DDC6"
WORDS_CSV = "data/french_words.csv"
SAVED_WORDS_CSV = "data/words_to_learn.csv"
voicelist = Voices.list()
voices = { "French": voicelist["fr_FR"] + voicelist["fr_CA"], "English": voicelist["en_US"] + voicelist["en_AU"]}
print(voices)

try:
    word_data = pd.read_csv(SAVED_WORDS_CSV)
except FileNotFoundError:
    word_data = pd.read_csv(WORDS_CSV)
words = word_data.to_dict(orient="records")
to_learn = pd.DataFrame(columns=["French", "English"])
shuffle(words)
word = words.pop()

window = Tk()
window.title("flashy")
window.config(
    bg=BACKGROUND_COLOR,
    padx=50,
    pady=50,
    width=900,
    height=900,
              )

card_back = PhotoImage(file="images/card_back.png")
card_front = PhotoImage(file="images/card_front.png")
right_img = PhotoImage(file="images/right.png")
wrong_img = PhotoImage(file="images/wrong.png")
card_canvas = Canvas(
    width=800,
    height=576,
    bg=BACKGROUND_COLOR,
    border=0,
    highlightthickness=0,
)

def add_to_unknown(entry: dict):
    global to_learn
    to_learn = pd.concat([to_learn, pd.DataFrame([entry])], ignore_index=True)
    to_learn.to_csv(SAVED_WORDS_CSV, index=False)
    print(f"Added {entry}")

def say_it(say_language, say_word):
    global voices
    local_voice = choice(voices[say_language])
    print(f'{say_language}, {local_voice}')
    run(["/usr/bin/say", "-v", f"{local_voice}", say_word])

canvas_image = card_canvas.create_image(400, 263, image=card_front)
language = card_canvas.create_text(400, 150, text="", font=("Ariel", 40, "italic"), fill="black")
card_word = card_canvas.create_text(400, 263, text="", font=("Ariel", 60, "bold"), fill="black")
card_canvas.grid(column=0, row=0, columnspan=2)

def next_word():
    global words
    global word
    global next_word_wait
    if len(words) > 0:
        card_canvas.itemconfig(canvas_image, image=card_front)
        card_canvas.itemconfig(language, text="French")
        card_canvas.itemconfig(card_word, text=word["French"])
        say_it("French",word["French"])
        next_word_wait = window.after(3000, wrong_word)

def wrong_word():
    global word
    global next_word_wait
    window.after_cancel(next_word_wait)
    card_canvas.itemconfig(canvas_image, image=card_back)
    card_canvas.itemconfig(language, text="English")
    card_canvas.itemconfig(card_word, text=word["English"])
    say_it("English",word["English"])
    add_to_unknown(word)
    word = words.pop()
    window.after(2000, next_word)

def on_click_wrong():
    global next_word_wait
    window.after_cancel(next_word_wait)
    wrong_word()

def on_click_right():
    global next_word_wait
    global words
    global word
    window.after_cancel(next_word_wait)
    word = words.pop()
    next_word()

right_button = Button(
    text="right",
    bg=BACKGROUND_COLOR,
    activebackground=BACKGROUND_COLOR,
    bd=0,
    relief="flat",
    image=right_img,
    highlightthickness=0,
    command=on_click_right
)
right_button.grid(column=1, row=1)

wrong_button = Button(
    text="wrong",
    bg=BACKGROUND_COLOR,
    activebackground=BACKGROUND_COLOR,
    bd=0,
    relief="flat",
    image=wrong_img,
    highlightthickness=0,
    command=on_click_wrong
)
wrong_button.grid(column=0, row=1)
next_word_wait = window.after(1, next_word)

window.mainloop()
