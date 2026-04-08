# language-flashcards

A macOS flashcard app for learning vocabulary. Shows a word in the target language, reads it aloud via the system `say` voice, then flips to the English translation. Words you mark wrong are saved to a separate CSV so the next session focuses on what you missed.

## Requirements

- macOS (uses the built-in `say` command for text-to-speech)
- Python 3.10+
- Dependencies: `pandas`, `tkinter` (included with most Python installs)

```
pip install pandas
```

## Usage

```
python main.py -l <language>
```

### Options

| Flag | Default | Description |
|------|---------|-------------|
| `-l`, `--lang` | *(required)* | Language name or code (e.g. `German`, `de`) |
| `-n`, `--no-save` | off | Don't save missed words to the saved CSV |
| `-i`, `--interval` | `3` | Seconds before the card auto-flips |
| `-r`, `--rate` | `175` | Speech rate in words per minute |

### Examples

```bash
# German at default speed
python main.py -l German

# Spanish, slower speech, longer interval
python main.py -l es -r 140 -i 5

# Japanese, don't save misses
python main.py -l Japanese --no-save
```

### Supported languages

`Arabic`, `Chinese`, `Dutch`, `French`, `German`, `Hindi`, `Italian`, `Japanese`, `Korean`, `Polish`, `Portuguese`, `Russian`, `Spanish`, `Swedish`, `Turkish`

Regional codes like `zh-CN`, `pt-BR`, and aliases like `mandarin` are also accepted.

## How it works

1. The card shows the foreign word and reads it aloud.
2. After `--interval` seconds the card auto-flips to English (marking it as unknown).
3. Press the **right** button if you knew the word — it advances without saving.
4. Press the **wrong** button to flip early and mark it as unknown.
5. Unknown words are appended to `data/saved_<language>_words.csv`. The next session loads that file automatically so you drill your weak spots until you clear them all.

## Data files

CSVs live in `data/` and must have two columns: `<LanguageName>` and `English`.

```
data/
  german_words.csv          # original word list
  saved_german_words.csv    # auto-generated: words you've missed
```

To reset progress for a language, delete the corresponding `saved_*` file.

## Voices

The app uses macOS Enhanced and Premium voices. If no suitable voice is found for a language, audio is silently skipped. Install additional voices via **System Settings → Accessibility → Spoken Content → System Voice → Manage Voices**.
