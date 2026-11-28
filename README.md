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
page on your own computer. Your words and progress stay on your Mac. You can set it up yourself in a few
commands: see [How it works](#how-it-works) and [Set it up on your own computer](#set-it-up-on-your-own-computer).

I've also built a similar app for learning **Spanish**, focusing on the Argentinian dialect:
[spanish-lessons](https://github.com/laurenball/spanish-lessons).

---

## A lesson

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
practising are worked back into new lessons after 1, 2, 4, 7, 14 and 30 days. Each lesson also adjusts its
difficulty: if you marked a lot of words recently, the next one is easier; if you marked very few, it's a bit
harder.

From 7:00 each morning a reminder asks whether you want to open the lesson now, later (it asks again in two
hours) or not today. **Another one** writes another lesson whenever you want one.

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
- **Adaptive difficulty.** The share of words you marked in recent lessons is passed into the next prompt,
  aiming for 10–25% new words, which suits a beginner.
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
| `setup.sh`, `install.sh`, `uninstall.sh` | Setup, and turning the background jobs on and off |

---

## Set it up on your own computer

### What you need

- A **Mac**. The reminders, background jobs and fallback voices are macOS features.
- **Python 3.10 or newer** (`python3 --version`).
- **[Claude Code](https://docs.claude.com/en/docs/claude-code)**, logged in (see below).
- For the default voice: **[Homebrew](https://brew.sh)** and about 1.5 GB of disk space.
  [uv](https://docs.astral.sh/uv/) is used if you have it.

### Install

```sh
git clone https://github.com/laurenball/chinese-lessons.git
cd chinese-lessons
cp config.example.json config.json    # optional: reminder times, voice, models
./setup.sh
```

`setup.sh` checks the requirements, installs the voice and starts two background jobs: the lesson page at
**http://localhost:8643**, and the morning check. The first lesson takes a minute or two to write.
`./uninstall.sh` stops the background jobs; your data stays in `data/`.

### Claude: subscription or API key

Every lesson, word or sentence explanation and writing check is one request to Claude, made through
Claude Code.

- **Recommended: a Claude subscription (Pro or Max).** Run `claude` once and log in with your claude.ai
  account. Requests then count towards your plan's usage, with no extra cost.
- **An Anthropic API key costs money for every request.** Claude Code also works with an
  `ANTHROPIC_API_KEY`, which is billed per use by the Anthropic API, separately from any subscription. A
  lesson every day plus every word you click adds up, so use a key only if you don't have a subscription, and
  watch your usage in the [Anthropic console](https://console.anthropic.com). If you have both, make sure
  `ANTHROPIC_API_KEY` isn't set where the app runs, or Claude Code will use the key instead of your plan.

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

1. `LESSON_SYSTEM` in `app/core.py`: the characters, setting and level, in plain English. `LESSON_SHAPE` is the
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
