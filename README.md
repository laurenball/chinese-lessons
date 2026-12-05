# Chinese lessons

This is a small project I built to help with learning a new language. It gives you a new lesson every day,
using conversation to teach you the language in the context of how it is actually used, as well as key
cultural elements that are important shared context between people who speak the language. You practise
both reading and listening, with the English translation close by to keep you moving through the lesson,
which keeps the cognitive load manageable for everyday use. You can click on any word to see its meaning
and any context you need.

The app, *Chinese 中文*, is for a beginner learning Mandarin Chinese. Alongside everyday conversation, it
teaches commonly used phrases from ancient texts that most people know and use in everyday life.

**How it works, briefly:** each morning a background job on your Mac asks Claude to write the day's
lesson as structured data, built around the words you've marked as unknown and the level you've been
reading at. A local, open-source voice model reads every line aloud, and the lesson opens as a small web
page on your own computer. Your words and progress stay on your Mac. To install it, see
[Install it](#install-it) below; there's more on [how it works](#how-it-works) further down.

I've also built a similar app for learning **Spanish**, focusing on the Argentinian dialect:
[spanish-lessons](https://github.com/laurenball/spanish-lessons).

There are also two city editions of the Spanish app: a [Miami edition](https://github.com/laurenball/spanish-lessons-miami)
for a beginner who has just moved to Miami, and a [New York edition](https://github.com/laurenball/spanish-lessons-nyc)
for an intermediate learner who has just moved to New York.

For Spanish speakers, there's also [Português do dia](https://github.com/laurenball/portugues-lecciones), for a
beginner learning Brazilian Portuguese as it's spoken in Rio de Janeiro.

---

## Install it

You need a Mac and a Claude subscription (Pro or Max). The lessons are written by Claude through Claude Code,
Anthropic's app for using Claude on your computer, so they run on the subscription you already have, with
nothing extra to pay. Each lesson uses a little of your plan's usage.

It takes about 10 minutes. Step 2 sets up Claude Code; the installer in step 3 does everything else, and asks
before installing anything.

1. Open **Terminal** (⌘ Space, then type *Terminal*).
2. Install Claude Code and log in. Skip this step if you already use Claude Code.
   - Paste this and press Return:

     ```
     curl -fsSL https://claude.ai/install.sh | bash
     ```

   - Then start Claude Code:

     ```
     ~/.local/bin/claude
     ```

     Follow its steps to log in with your Claude account. When you reach the chat prompt, type `/exit` and
     press Return.
3. Install the app. Paste this and press Return:

   ```
   curl -fsSL https://raw.githubusercontent.com/laurenball/chinese-lessons/main/get.sh | bash
   ```

4. Answer the installer's questions. Depending on what's already on your Mac, it may:
   - install Homebrew, the standard tool for installing software on a Mac. It asks for your Mac password, so
     you need to be an administrator on the Mac. The password isn't shown as you type it.
   - offer to download Kokoro (about 1.5 GB), a free, open-source voice model that runs on your Mac. It sounds
     more natural than the Mac's built-in voices, though it still isn't perfect. It's recommended; if you skip
     it, the app uses the Mac's voices, and you can add Kokoro later by running the installer again.
5. Your lesson page opens at **http://localhost:8643**. Bookmark it. The first lesson takes a minute or two
   to write.

From then on, a reminder offers each day's lesson at 7:00, or when you next use your Mac if it was off or asleep. You
can also just open the bookmark.

**Good to know**

- The app is installed in a folder called `chinese-lessons` in your home folder. Your words, progress and lessons
  are kept there, on your Mac.
- To update to the latest version, or to retry if something went wrong, run the line from step 3 again. Your
  progress is kept.
- To uninstall, run `~/chinese-lessons/uninstall.sh`, which stops the reminders and the lesson page. You can then
  delete the folder. The Kokoro voice model is stored separately, in `~/.cache/huggingface`.

---

## A lesson

### The morning reminder

The reminder appears at 7:00 if your Mac is on. If it's off or asleep then, the reminder appears within
half an hour of you starting to use it, at any time until 22:00. It asks whether you want to open the lesson
now, later (it asks again in two hours) or not today. Once you've opened the day's lesson, it stops asking.

If you didn't open the last lesson, no new one is written the next day: the reminder offers that
lesson again, so you never fall behind with a pile of unread lessons.

<img src="docs/screenshots/reminder.png" width="420" alt="The morning reminder: Chinese, 早上好 zǎoshang hǎo! Today's conversation is ready: 买外套 · Buying a Coat. Shall we? with buttons Not today, Later and 好! Let's go">

### The conversation

Each lesson is a short scene from an ongoing story set in Chengdu. Sam has just moved there and is a
beginner, like you. Next door lives Wáng nǎinai, who does tai chi in the park every morning and quotes the
classics. Her granddaughter Xiǎoyǔ works in a bubble tea shop and speaks casual, modern Chinese. The story
carries on from day to day, with scenes from everyday life: the teahouse, hotpot, buying vegetables, WeChat,
the weather.

<img src="docs/screenshots/lesson.png" width="720" alt="The top of a lesson: title, scene, display options, and the first lines of dialogue in pinyin with tone colours, characters underneath and marked words">

- Pinyin comes first, with the characters small underneath. Switch between **Pinyin**, **Pinyin + 汉字**
  and **汉字** only.
- **Tone colours** give each of the four tones its own colour, so you see the melody of each word.
- 🔊 Every line can be played aloud, or the whole conversation at once, with a pause button.
  🐢 **Slow** plays it at 75%.
- **English** shows the translation under each line, and **literal** gives a word-by-word version.
- ❓ **explain** on a line breaks down how the sentence is built, what each particle is doing, and gives two
  similar sentences.

### Tap a word

Click any word you don't know and it's highlighted, with its pinyin, characters and meaning, and you can
hear it on its own. Everything you mark is saved and comes back in later lessons until you mark it as
learned.

<img src="docs/screenshots/word.png" width="640" alt="The word zǎo shang 早上 highlighted, with a popup showing its pinyin, characters, meaning and a play button">

### Ancient wisdom

Each lesson, Wáng nǎinai uses a well-known line from the classics (the *Dào Dé Jīng*, the *Analects*,
*Zhuāngzǐ*, the *Yì Jīng* and others) in the conversation. The card shows it in the original traditional
characters, word by word, with a literal and a real meaning, how it came up in the story, a note on the
text, and how classical Chinese differs from the way people speak today.

<img src="docs/screenshots/wisdom.png" width="720" alt="Ancient wisdom: 天行健，君子以自强不息 from the Yì Jīng, word by word, with its literal meaning, real meaning, place in the story and a note on classical vs modern Chinese">

### Character pattern

One building block of Chinese characters per lesson, shown in a few common characters, with the ones
from that day's conversation outlined. There's nothing to memorise: it's there so you start to notice how
characters are put together.

<img src="docs/screenshots/pattern.png" width="720" alt="Character pattern: the rain radical in 雨 rain, 雪 snow, 雾 fog, 雷 thunder and 零 zero">

### Grammar and questions

A short grammar note about a structure from that day's conversation, often with tips on how tones change
in speech, and two comprehension questions.

<img src="docs/screenshots/grammar-questions.png" width="720" alt="A grammar note about 了 at the end of a sentence, followed by two answered comprehension questions">

### Say something

A tiny task tied to the story, such as replying to a message from Xiǎoyǔ. You can answer in pinyin, even
without tone marks, or in characters. You get the corrected sentence with tones, how Xiǎoyǔ would say it
casually, and a short explanation of each change.

<img src="docs/screenshots/writing.png" width="720" alt="A pinyin answer corrected with tone marks and characters, how Xiǎoyǔ would say it, and three short explanations">

### Your words, and the next lesson

*My words* lists everything you've marked, with its pinyin and the sentence you found it in. Words you're
practising are worked back into new lessons after 1, 2, 4, 7, 14 and 30 days.

### The level moves with you

Levels run from HSK 1 to HSK 5. At the end of each lesson you can rate it: 😓 too hard, 👍 just right or
😴 too easy. In the first few weeks your ratings quickly find the right level. After that it moves up slowly,
over months, once your ratings, marked words, answers and writing all show you're ready, and steps back down
if lessons get too hard. The current level is shown next to the date.

**Another one** writes another lesson whenever you want one.

---

## How it works

```mermaid
flowchart LR
  J["launchd, every 30 min<br/>check.py"] -->|"morning, no lesson yet"| G["core.generate()"]
  G -->|"prompt: story so far, words due for review,<br/>difficulty, what's been taught"| C["claude -p<br/>(no tools)"]
  C -->|"lesson as JSON"| G
  G -->|"each line"| T["tts/speak.py<br/>(Kokoro, local)"]
  T -->|"one WAV per line"| D[("data/<br/>SQLite + lessons + audio")]
  G --> D
  J -->|"reminder dialog"| U(("you"))
  U -->|"browser"| S["server.py<br/>localhost:8643"]
  S --> D
  S -->|"explain a word or sentence, check writing"| C
```

- **Lessons are structured data.** Claude returns one JSON object per lesson: every line split into words,
  each with characters, pinyin and meaning, plus translations, the classical quote, the character pattern, a
  grammar note, questions, a speaking task and an updated story summary. The app records which quotes,
  patterns, grammar topics and new words have been taught, so the next lesson picks new ones. Parsing
  tolerates code fences and stray text, and generation retries once.
- **Pinyin rules are part of the prompt.** Syllables are spaced and match the characters one to one, tone
  sandhi isn't written into the spelling (it's explained in notes instead), and classical quotes must be
  famous, well-attested lines quoted exactly.
- **Spaced review from your clicks.** A marked word is due again after 1, 2, 4, 7, 14 and then 30 days,
  and is worked into a new scene each time, until you mark it learned.
- **A level that moves.** `LEVELS` in `app/core.py` is the ladder and `update_level()` the rules for
  moving along it; the last rating and the share of words marked recently also fine-tune each lesson.
- **A continuing story.** Each lesson rewrites a short running summary (at most 120 words), which keeps the
  characters and plot consistent without sending old lessons back to Claude.
- **Small and local.** The app uses only the Python standard library and a single HTML page. Your words,
  progress, lessons and audio are in `data/` (SQLite and JSON) on your Mac. Only the lesson requests go to
  Claude.
- **Claude runs with no tools** (`--tools ""`): it can only return text, and can't read or change your files.
- **Audio is made with the lesson**, before it appears, so it's ready when you open it. Any line without
  audio falls back to the browser's voice.

| File | What it does |
|---|---|
| `app/core.py` | Settings, database, the lesson prompt, calling Claude, review spacing, difficulty, audio |
| `app/server.py` | The local web server: the lesson, marking words, explanations, writing feedback, audio files |
| `app/check.py` | The half-hourly background check: writes the morning lesson and shows the reminder |
| `app/static/index.html` | The whole page, in one file |
| `tts/speak.py` | Turns lines into audio with Kokoro |
| `get.sh` | The one-line install: downloads or updates the app, then runs `setup.sh` |
| `setup.sh`, `install.sh`, `uninstall.sh` | Setup, and turning the background jobs on and off |

---

## More details

### Claude

Lessons are written by Claude through Claude Code, using your Claude subscription (Pro or Max): run
`claude` once and log in. Each lesson, explanation and writing check counts towards your plan's usage, with
no extra cost. Claude Code can also run on an API key, but that's billed for every request, so it isn't
recommended for daily use.

`lesson_model` (empty means your Claude Code default) and `quick_model` (used for explanations; Sonnet by
default, because accuracy with tones matters more than speed) are set in `config.json`. To use a different
model provider, replace `ask_claude()` in `app/core.py`, the only place the app calls a model.

### Voice

Set `"voice"` in `config.json`, then run `./setup.sh` again.

| `voice` | What it is | Setup |
|---|---|---|
| `"kokoro"` (default) | [Kokoro](https://huggingface.co/hexgrad/Kokoro-82M), an open-source voice model (Apache 2.0) that runs on your Mac, offline and free. Sam, Wáng nǎinai and Xiǎoyǔ each have their own voice. | Installed by `setup.sh` into `tts/.venv`, with its Mandarin support |
| `"mac"` | Your Mac's built-in voices. Better if you download an *Enhanced* or *Premium* Chinese voice: System Settings → Accessibility → Spoken Content → ⓘ next to System voice. | None |
| `"none"` | No audio for lines. | None |

Each character's voice and speed is in `kokoro_voices` (see Kokoro's
[voice list](https://huggingface.co/hexgrad/Kokoro-82M/blob/main/VOICES.md)). Single words you click always use
the Mac's voice, so they play instantly. To use another engine, replace `tts/speak.py`: it reads
`{"voices", "default", "lines": [{"speaker", "text"}]}` as JSON and writes one WAV file per line.

### Adapting it

To learn another language with its own script, or Chinese with different characters, a different city or a
different level, fork the repo and change:

1. `LESSON_SYSTEM` in `app/core.py`: the characters and setting, in plain English, and `LEVELS` for the level ladder. `LESSON_SHAPE` is the
   JSON each lesson returns, if you want different sections.
2. The labels in `app/static/index.html` and the reminder in `app/check.py`.
3. `kokoro_lang` and `kokoro_voices` in `app/core.py` (Kokoro has English, Spanish, French, Hindi, Italian,
   Japanese, Brazilian Portuguese and Mandarin).
4. `port`, the database name, and the background job names (`com.chinese.*`) in `install.sh` and
   `uninstall.sh`, if you want to run it alongside this one.

### Tests

```sh
python3 -m unittest discover -s tests -v
```

The tests cover reading Claude's output, word normalisation, review spacing, the difficulty measure,
settings and the voice switch. They run on every push with GitHub Actions (Python 3.10–3.13).

## Licence

MIT. Kokoro is Apache 2.0.
