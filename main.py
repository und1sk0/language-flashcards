from tkinter import *
import pandas as pd
from random import shuffle
from subprocess import run

BACKGROUND_COLOR = "#B1DDC6"
VOICES = {
    "French": "Audrey (Premium)",
    "English": "Matilda (Premium)"
}
word_data = pd.read_csv("data/french_words.csv")
words = word_data.to_dict(orient="records")
shuffle(words)
word = words.pop()
unknown_words = []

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

def say_it(say_language, say_word):
    run(["/usr/bin/say","-v",VOICES[say_language],say_word])

canvas_image = card_canvas.create_image(400, 263, image=card_front)
language = card_canvas.create_text(400, 150, text="Français", font=("Ariel", 40, "italic"), fill="black")
card_word = card_canvas.create_text(400, 263, text=word["French"], font=("Ariel", 60, "bold"), fill="black")
card_canvas.grid(column=0, row=0, columnspan=2)
say_it("French", word["French"])

def next_word():
    global words
    global word
    if len(words) > 0:
        word = words.pop()
        card_canvas.itemconfig(canvas_image, image=card_front)
        card_canvas.itemconfig(language, text="French")
        card_canvas.itemconfig(card_word, text=word["French"])
        say_it("French",word["French"])

def wrong_word():
    global word
    global unknown_words
    card_canvas.itemconfig(canvas_image, image=card_back)
    card_canvas.itemconfig(language, text="English")
    card_canvas.itemconfig(card_word, text=word["English"])
    say_it("English",word["English"])
    unknown_words.append(word)
    print(unknown_words)
    window.after(5000, next_word)

right_button = Button(
    text="right",
    bg=BACKGROUND_COLOR,          # this works
    activebackground=BACKGROUND_COLOR,
    bd=0,
    relief="flat",
    image=right_img,
    highlightthickness=0,
    command=next_word
)
right_button.grid(column=1, row=1)

wrong_button = Button(
    text="wrong",
    bg=BACKGROUND_COLOR,          # this works
    activebackground=BACKGROUND_COLOR,
    bd=0,
    relief="flat",
    image=wrong_img,
    highlightthickness=0,
    command=wrong_word
)
wrong_button.grid(column=0, row=1)

window.mainloop()
