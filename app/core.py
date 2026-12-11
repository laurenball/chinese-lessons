"""Shared logic: config, database, calling Claude, generating lessons (Mandarin, beginner)."""
import datetime as dt
import json
import os
import re
import shutil
import sqlite3
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
LESSONS = DATA / "lessons"
DB_PATH = DATA / "chinese.db"
CONFIG_PATH = ROOT / "config.json"
LOCK = DATA / "generating.lock"
AUDIO = DATA / "audio"
TTS = ROOT / "tts"  # local Kokoro install, see tts/setup.sh

DEFAULT_CONFIG = {
    "port": 8643,
    "morning_hour": 7,
    "quiet_hour": 22,
    "snooze_minutes": 120,      # reminder repeats at most every 2 hours
    "start_level": "HSK 1-2",    # where the level ladder starts; it then moves by itself (see LEVELS)
    "claude_path": shutil.which("claude") or next(
        (p for p in (str(Path.home() / ".local/bin/claude"), "/opt/homebrew/bin/claude", "/usr/local/bin/claude")
         if Path(p).exists()), "claude"),
    # Voice for whole lines: "kokoro" (local open-source model, needs tts/setup.sh), "mac" (the browser's
    # built-in voices, no setup) or "none". Single words always use the browser's voice.
    "voice": "kokoro",
    "kokoro_lang": "z",
    "kokoro_voices": {"Xiǎoyǔ": ["zf_xiaobei", 1.0], "Xiaoyu": ["zf_xiaobei", 1.0], "nǎinai": ["zf_xiaoni", 0.9], "nainai": ["zf_xiaoni", 0.9], "Sam": ["zf_xiaoxiao", 1.0]},   # speaker name contains key -> [voice, speed]
    "kokoro_default": ["zm_yunyang", 1.0],
    "lesson_model": "",
    "quick_model": "sonnet",     # accuracy matters more than speed for tones
}


def config():
    cfg = dict(DEFAULT_CONFIG)
    if CONFIG_PATH.exists():
        cfg.update(json.loads(CONFIG_PATH.read_text()))
    return cfg


def today():
    return dt.date.today().isoformat()


def now_iso():
    return dt.datetime.now().isoformat(timespec="seconds")


# ---------------------------------------------------------------- database

SCHEMA = """
CREATE TABLE IF NOT EXISTS lessons (
  date TEXT PRIMARY KEY, title TEXT, word_count INTEGER,
  created_at TEXT, opened_at TEXT, completed_at TEXT, quiz_score TEXT
);
CREATE TABLE IF NOT EXISTS words (
  id INTEGER PRIMARY KEY,
  term TEXT NOT NULL,            -- characters
  norm TEXT NOT NULL UNIQUE,
  pinyin TEXT,
  kind TEXT DEFAULT 'word',      -- word | sentence | classical
  meaning TEXT,
  note TEXT,
  context TEXT,                  -- the sentence, in pinyin + characters
  first_date TEXT, last_marked TEXT,
  times_marked INTEGER DEFAULT 1, times_reused INTEGER DEFAULT 0, last_reused TEXT,
  known INTEGER DEFAULT 0
);
CREATE TABLE IF NOT EXISTS marks (date TEXT, norm TEXT, PRIMARY KEY (date, norm));
CREATE TABLE IF NOT EXISTS taught (term TEXT, kind TEXT, date TEXT, PRIMARY KEY (term, kind));
CREATE TABLE IF NOT EXISTS writing (date TEXT PRIMARY KEY, prompt TEXT, answer TEXT, feedback TEXT, created_at TEXT);
CREATE TABLE IF NOT EXISTS explain_cache (key TEXT PRIMARY KEY, value TEXT);
CREATE TABLE IF NOT EXISTS state (key TEXT PRIMARY KEY, value TEXT);
"""


def db():
    DATA.mkdir(exist_ok=True)
    LESSONS.mkdir(exist_ok=True)
    con = sqlite3.connect(DB_PATH, timeout=10)
    con.row_factory = sqlite3.Row
    con.executescript(SCHEMA)
    if "feel" not in [r[1] for r in con.execute("PRAGMA table_info(lessons)")]:
        con.execute("ALTER TABLE lessons ADD COLUMN feel TEXT")  # too hard / just right / too easy
    return con


def get_state(con, key, default=None):
    row = con.execute("SELECT value FROM state WHERE key=?", (key,)).fetchone()
    return row["value"] if row else default


def set_state(con, key, value):
    con.execute("INSERT OR REPLACE INTO state(key,value) VALUES(?,?)", (key, value))
    con.commit()


def norm(term):
    return re.sub(r"[\s，。！？、；：“”‘’「」《》（）…,.!?;:\"'()]+", "", term.strip().lower())


# ---------------------------------------------------------------- claude

def ask_claude(prompt, system, model=""):
    cfg = config()
    cmd = [cfg["claude_path"], "-p", "--tools", "", "--no-session-persistence",
           "--strict-mcp-config", "--output-format", "text", "--system-prompt", system]
    if model:
        cmd += ["--model", model]
    env = dict(os.environ)
    # Always use the Claude subscription Claude Code is logged in with, never pay-per-use API billing.
    for key in ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN"):
        env.pop(key, None)
    env["PATH"] = f"{Path(cfg['claude_path']).parent}:/opt/homebrew/bin:/usr/bin:/bin:" + env.get("PATH", "")
    out = subprocess.run(cmd, input=prompt, capture_output=True, text=True,
                         timeout=600, cwd=str(DATA), env=env)
    if out.returncode != 0:
        raise RuntimeError(f"claude failed: {out.stderr.strip() or out.stdout.strip()}")
    return extract_json(out.stdout)


def extract_json(text):
    text = text.strip()
    fence = re.search(r"```(?:json)?\s*(.*?)```", text, re.S)
    if fence:
        text = fence.group(1).strip()
    start = min([i for i in (text.find("{"), text.find("[")) if i != -1], default=0)
    # raw_decode stops at the end of the JSON, so a note Claude adds after it doesn't break parsing
    return json.JSONDecoder().raw_decode(text[start:])[0]


# ---------------------------------------------------------------- lessons

LESSON_SYSTEM = """You write daily Mandarin Chinese lessons for one adult BEGINNER whose native language is English. You output ONLY a JSON object, no prose, no code fences.

Philosophy: the learner is learning to SPEAK and UNDERSTAND. Pinyin is the main way they read. Characters are shown small and are NOT the focus — just gentle exposure, plus one tiny "pattern" per lesson so they slowly learn to recognise how characters are built. Ancient spiritual texts are a source of wonder and meaning, introduced through a character in the story.

The ongoing story (slice of life, keep continuity), set in Chengdu:
- Sam — a woman (she/her) from abroad who just moved to Chengdu, a beginner at Chinese like the learner. Speaks very simple, sometimes slightly wrong Chinese (others gently correct or rephrase). Curious about everything.
- 王奶奶 Wáng nǎinai — Sam's neighbour, 70s, does tai chi in the park every morning, drinks tea, loves the classics. She often drops a line from the 道德经, 论语, 庄子, 心经, 易经, 孟子, 六祖坛经 etc. into everyday situations — warmly, sometimes funnily.
- 小雨 Xiǎoyǔ — her granddaughter, 25, works at a bubble tea shop and does photography. Very casual, modern speech (哈哈, 好吧, 没事, 真的假的, 绝了, 牛, 太…了吧). Teases grandma, explains things to Sam in simple words.
Scenes: the teahouse in 人民公园, hotpot, buying vegetables, the 文殊院 temple, tai chi, the subway, weather, Sichuan food being too spicy, phones/WeChat, everyday small talk. Use standard Mandarin (putonghua); an occasional Sichuan word (like 巴适) is fine if glossed.

Language rules:
- Simplified characters. Pinyin with tone marks, with a SPACE between every syllable even inside one word ("nǐ hǎo", "péng you", "xǐ huan"), the number of syllables matching the number of characters, with tone sandhi NOT applied in the spelling (write 不 as bù, 一 as yī, 你好 as nǐ hǎo) — but mention sandhi in notes when relevant.
- Vocabulary and sentence length at the level given in each request, in natural spoken sentences. Introduce only 3-6 genuinely new useful words per lesson and repeat them.
- Tokenise every line into WORDS (not single characters, unless a word is one character). Punctuation gets its own token with only "h".
- Natural casual speech, not textbook. Use particles (吧, 呢, 啊, 嘛, 了) naturally.
- Classical quotes: ONLY use famous, well-attested lines and quote the received text exactly. If not sure of the exact wording, choose a more famous line."""

LESSON_SHAPE = """{
  "title": {"h": "short Chinese title", "p": "pinyin", "en": "English"},
  "scene_en": "1-2 sentence scene setting in English",
  "lines": [
    {"speaker": "Sam|Wáng nǎinai|Xiǎoyǔ", "tokens": [{"h": "你好", "p": "nǐ hǎo", "m": "hello"}, {"h": "，"}], "en": "natural English translation", "lit": "literal word-by-word English"}
  ],
  "new_words": ["the 3-6 new words of the day, as characters"],
  "pattern": {"component": "氵", "p": "shuǐ", "name": "water radical", "meaning": "water", "how": "1-3 sentences: how this component shows up and what it hints at, plus a little visual mnemonic",
              "examples": [{"h": "河", "p": "hé", "m": "river", "in_lesson": false}]},
  "wisdom": {"source": "Dào Dé Jīng 道德经, chapter 8", "traditional": "上善若水。", "tokens": [{"h": "上", "p": "shàng", "m": "highest"}],
             "literal": "word-by-word literal English", "meaning": "a clear English translation", "about": "1-2 sentences about the text/author", "classical_note": "one thing about how classical Chinese works here vs modern speech (e.g. 若 = modern 像)", "reflection": "a gentle question to think about, in English", "in_story": "how Wáng nǎinai used it in today's scene"},
  "grammar_note": {"title": "...", "body": "short, beginner-friendly English explanation with pinyin+character examples"},
  "questions": [{"q": "comprehension question in English", "options": ["a", "b", "c"], "answer": 0, "explain": "short explanation"}],
  "writing": {"prompt": "a tiny task in English: say/reply something simple in Chinese, 1-2 short sentences, tied to the scene", "hint": "words they can use, in pinyin + characters"},
  "review_words_used": ["review words you worked in, as characters"],
  "story_summary": "updated running summary of the series so far, max 120 words, English"
}"""


def review_candidates(con, n=6):
    rows = con.execute("""SELECT term, pinyin, meaning, times_reused, last_reused FROM words
                          WHERE known=0 AND kind='word' ORDER BY COALESCE(last_reused,'') ASC, times_marked DESC""").fetchall()
    out, t = [], dt.date.today()
    for r in rows:
        gap = [1, 2, 4, 7, 14, 30][min(r["times_reused"], 5)]
        if r["last_reused"] and (t - dt.date.fromisoformat(r["last_reused"])).days < gap:
            continue
        out.append(r)
        if len(out) >= n:
            break
    return out


def unknown_rate(con, n=10):
    rows = con.execute("""SELECT l.date, l.word_count, COUNT(m.norm) AS marked FROM lessons l
                          LEFT JOIN marks m ON m.date=l.date WHERE l.opened_at IS NOT NULL
                          GROUP BY l.date ORDER BY l.created_at DESC LIMIT ?""", (n,)).fetchall()
    words = sum(r["word_count"] or 0 for r in rows)
    return sum(r["marked"] for r in rows) / words if words else None


# The level moves by itself, and deliberately slowly: a lesson that's too hard is worse than one a bit too easy.
# The share of words marked only shows whether lessons fit the current level (they're written to fit it),
# not that the level is mastered, so on its own it never moves the level up. The clearest signal is the
# rating at the end of each lesson: too hard / just right / too easy.
#
# First CALIBRATION_DAYS of using the app, to find the right starting point quickly:
#   up:   2 of the last 3 lessons at this level rated "too easy", none "too hard"
#   down: the last lesson rated "too hard", or over DOWN_ABOVE of words marked in the last 2
# After that (a step is months of work):
#   up:   ALL of: at least the level's minimum days and UP_LESSONS worked lessons at this level; across the last
#         15: under UP_BELOW of words marked, quiz answers at least 85% right, no "too hard" rating, and
#         (if any writing was done) on average at most 1.5 corrections per answer
#   down: 2 of the last 5 lessons rated "too hard", or over DOWN_ABOVE of words marked across the last 5
# "Worked" lessons are ones finished, rated, or with a word marked; skimmed lessons don't count.
LEVELS = [  # (name, what it means for the writer, number of short lines, minimum days at this level before moving up)
    ("HSK 1", "absolute beginner (HSK 1): very short sentences, the most common words, lots of repetition", "8-10", 60),
    ("HSK 1-2", "beginner (HSK 1-2): short natural sentences, mostly HSK 1-2 vocabulary", "10-14", 75),
    ("HSK 2", "beginner (HSK 2): short sentences, all of HSK 2, simple 了 and 过", "12-14", 90),
    ("HSK 2-3", "elementary (HSK 2-3): slightly longer sentences, some HSK 3 words, common complements", "12-16", 90),
    ("HSK 3", "elementary (HSK 3): HSK 3 vocabulary, 把 and 被 now and then, more connected speech", "14-18", 120),
    ("HSK 3-4", "lower intermediate (HSK 3-4): natural pace, some HSK 4 words and common chengyu", "16-20", 120),
    ("HSK 4", "intermediate (HSK 4): natural speech, opinions and stories, chengyu and slang glossed", "18-22", 150),
    ("HSK 5", "upper intermediate (HSK 5): natural speed and vocabulary, hardly any simplification", "20-24", 150),
]
UP_BELOW, DOWN_ABOVE = 0.07, 0.25
CALIBRATION_DAYS, UP_LESSONS = 21, 30


def current_level(con):
    start = next((i for i, l in enumerate(LEVELS) if l[0] == config()["start_level"]), 0)
    return int(get_state(con, "level", start))


def _days_since(iso):
    return (dt.date.today() - dt.date.fromisoformat(iso[:10])).days


def update_level(con):
    """Move at most one step up or down the ladder; see the rules above LEVELS."""
    idx = current_level(con)
    since = get_state(con, "level_since", "")
    rows = [r for r in con.execute(
        """SELECT l.created_at, l.word_count, l.completed_at, l.quiz_score, l.feel,
                  (SELECT COUNT(*) FROM marks m WHERE m.date=l.date) AS marked,
                  (SELECT feedback FROM writing w WHERE w.date=l.date) AS writing
           FROM lessons l WHERE l.opened_at IS NOT NULL AND l.created_at > ? ORDER BY l.created_at DESC""", (since,))
        if r["completed_at"] or r["marked"] or r["feel"]]
    feels = [r["feel"] for r in rows]

    def marked(rs):
        words = sum(r["word_count"] or 0 for r in rs)
        return sum(r["marked"] for r in rs) / words if words else 0

    def quiz(rs):
        scores = [tuple(map(int, r["quiz_score"].split("/"))) for r in rs if r["quiz_score"]]
        asked = sum(b for _, b in scores)
        return (sum(a for a, _ in scores) / asked if asked else None), len(scores)

    def corrections(rs):
        counts = []
        for r in rs:
            try:
                counts.append(len(json.loads(r["writing"]).get("notes", [])))
            except Exception:
                pass
        return sum(counts) / len(counts) if counts else 0

    first = con.execute("SELECT MIN(created_at) FROM lessons").fetchone()[0] or now_iso()
    new = idx
    if _days_since(first) < CALIBRATION_DAYS:
        if feels[:1] == ["hard"] or (len(rows) >= 2 and marked(rows[:2]) > DOWN_ABOVE):
            new = idx - 1
        elif feels[:3].count("easy") >= 2 and "hard" not in feels[:3]:
            new = idx + 1
    else:
        last15 = rows[:15]
        right, quizzes = quiz(last15)
        at_level = _days_since(since or (rows[-1]["created_at"] if rows else now_iso()))
        if feels[:5].count("hard") >= 2 or (len(rows) >= 5 and marked(rows[:5]) > DOWN_ABOVE):
            new = idx - 1
        elif (at_level >= LEVELS[idx][3] and len(rows) >= UP_LESSONS and marked(last15) < UP_BELOW
              and quizzes >= 5 and right >= 0.85 and "hard" not in feels[:15] and corrections(last15) <= 1.5):
            new = idx + 1
    new = max(0, min(len(LEVELS) - 1, new))
    if new != idx:
        set_state(con, "level", str(new))
        set_state(con, "level_since", now_iso())
    return new


def feel_note(con):
    """The learner's own rating of the last rated lesson, to fine-tune the next one."""
    row = con.execute("SELECT feel FROM lessons WHERE feel IS NOT NULL ORDER BY created_at DESC LIMIT 1").fetchone()
    return {"hard": " The learner said the last lesson was TOO HARD: make this one clearly easier, shorter lines, fewer new words.",
            "easy": " The learner said the last lesson was too easy: stretch a little more, but stay within this level."}.get(row["feel"] if row else "", "")


def build_lesson_prompt(con, lesson_id=None):
    level_name, level_desc, level_lines = LEVELS[current_level(con)][:3]
    cfg = config()
    extra = "" if not lesson_id or len(lesson_id) == 10 else \
        " This is a bonus extra episode today: continue where the last one left off, or a few hours later."
    summary = get_state(con, "story_summary",
                        "The series is just starting: Sam moved into an apartment in Chengdu last week. Wáng nǎinai lives next door, and her granddaughter Xiǎoyǔ visits often.")
    recent = [r["title"] for r in con.execute("SELECT title FROM lessons ORDER BY created_at DESC LIMIT 5")]
    known_count = con.execute("SELECT COUNT(*) FROM lessons").fetchone()[0]
    patterns = [r["term"] for r in con.execute("SELECT term FROM taught WHERE kind='pattern' ORDER BY date DESC LIMIT 80")]
    wisdom = [r["term"] for r in con.execute("SELECT term FROM taught WHERE kind='wisdom' ORDER BY date DESC LIMIT 80")]
    grammar = [r["term"] for r in con.execute("SELECT term FROM taught WHERE kind='grammar' ORDER BY date DESC LIMIT 30")]
    newwords = [r["term"] for r in con.execute("SELECT term FROM taught WHERE kind='word' ORDER BY date DESC LIMIT 150")]
    review = review_candidates(con)
    rate = unknown_rate(con)
    mistakes = []
    for w in con.execute("SELECT feedback FROM writing ORDER BY date DESC LIMIT 3"):
        try:
            mistakes += [x.get("why", "") for x in json.loads(w["feedback"]).get("notes", [])][:3]
        except Exception:
            pass

    if rate is None:
        difficulty = "No data yet — very gentle, absolute-beginner friendly (lesson 1-ish)."
    elif rate > 0.25:
        difficulty = f"Learner marked {rate:.0%} of words as unknown recently — make it EASIER: shorter lines, more repetition, fewer new words."
    elif rate < 0.10:
        difficulty = f"Learner marked only {rate:.0%} of words as unknown recently — make it slightly HARDER: a few more new words, slightly longer sentences."
    else:
        difficulty = f"Learner marked {rate:.0%} of words unknown recently — good level, keep it."

    difficulty += feel_note(con)
    return f"""Write today's lesson ({dt.date.today():%A %d %B %Y}). Lessons so far: {known_count}.

Level: {level_desc}. Dialogue: {level_lines} SHORT lines. One small scene.{extra}
Fine-tuning within this level: {difficulty}

Story so far: {summary}
Recent titles (don't repeat these scenes): {recent or 'none'}

New words already introduced in past lessons (reuse freely, these are familiar-ish): {newwords or 'none yet'}
Words the learner marked as unknown — weave in as review (at least 3 if available):
{json.dumps([{'h': r['term'], 'p': r['pinyin'], 'm': r['meaning']} for r in review], ensure_ascii=False) if review else 'none yet'}

Character patterns already taught (choose a NEW, common, useful component; prefer one appearing in today's dialogue): {patterns or 'none yet — start with something very common like 人/亻, 口, 氵, 木, 女, 心/忄'}
Classical lines already used (choose a DIFFERENT one; vary the source text): {wisdom or 'none yet'}
Grammar notes already covered (pick a new topic suited to this level): {grammar or 'none yet'}
Recent writing mistakes to gently target (optional): {mistakes or 'none yet'}

Wáng nǎinai should say the classical line (in its original form) somewhere in the dialogue, naturally, and someone reacts in casual modern Chinese.
Questions: exactly 2 multiple-choice comprehension questions (in English).

Return JSON with exactly this shape:
{LESSON_SHAPE}"""


def lesson_path(date):
    return LESSONS / f"{date}.json"


def load_lesson(date):
    p = lesson_path(date)
    return json.loads(p.read_text()) if p.exists() else None


def count_words(lesson):
    return sum(1 for l in lesson["lines"] for t in l["tokens"] if t.get("p"))


def generate(date=None, force=False):
    date = date or today()
    if lesson_path(date).exists() and not force:
        return load_lesson(date)
    if LOCK.exists() and (dt.datetime.now().timestamp() - LOCK.stat().st_mtime) < 900:
        return None
    DATA.mkdir(exist_ok=True)
    LOCK.write_text(now_iso())
    try:
        con = db()
        lesson, last = None, None
        for _ in range(2):
            try:
                level = LEVELS[update_level(con)][0]
                lesson = ask_claude(build_lesson_prompt(con, date), LESSON_SYSTEM, config()["lesson_model"])
                assert lesson.get("lines") and all(l.get("tokens") for l in lesson["lines"])
                break
            except Exception as e:
                lesson, last = None, e
        if lesson is None:
            raise RuntimeError(f"lesson generation failed: {last}")
        lesson["date"] = date
        lesson["level"] = level
        make_audio(lesson, date)  # before saving, so the lesson appears with its audio ready
        lesson_path(date).write_text(json.dumps(lesson, ensure_ascii=False, indent=2))
        t = lesson.get("title", {})
        con.execute("INSERT OR REPLACE INTO lessons(date,title,word_count,created_at) VALUES(?,?,?,?)",
                    (date, f"{t.get('h','')} · {t.get('en','')}", count_words(lesson), now_iso()))
        day = date[:10]
        if lesson.get("pattern"):
            con.execute("INSERT OR IGNORE INTO taught VALUES(?,?,?)", (lesson["pattern"]["component"], "pattern", day))
        if lesson.get("wisdom"):
            w = lesson["wisdom"]
            con.execute("INSERT OR IGNORE INTO taught VALUES(?,?,?)", (f"{w['traditional']} ({w['source']})", "wisdom", day))
        if lesson.get("grammar_note"):
            con.execute("INSERT OR IGNORE INTO taught VALUES(?,?,?)", (lesson["grammar_note"]["title"], "grammar", day))
        for nw in lesson.get("new_words", []):
            con.execute("INSERT OR IGNORE INTO taught VALUES(?,?,?)", (nw, "word", day))
        for term in lesson.get("review_words_used", []):
            con.execute("UPDATE words SET times_reused=times_reused+1, last_reused=? WHERE norm=?", (day, norm(term)))
        if lesson.get("story_summary"):
            set_state(con, "story_summary", lesson["story_summary"])
        con.commit()
        return lesson
    finally:
        LOCK.unlink(missing_ok=True)


def current_lesson_id():
    """The lesson to offer now: today's if it exists; otherwise the last lesson if it hasn't been opened yet, so
    skipped days don't pile up unread lessons; otherwise today's, still to be written."""
    t = today()
    if lesson_path(t).exists():
        return t
    last = db().execute("SELECT date, opened_at FROM lessons ORDER BY created_at DESC LIMIT 1").fetchone()
    if last and not last["opened_at"] and lesson_path(last["date"]).exists():
        return last["date"]
    return t


def next_lesson_id():
    t = today()
    if not lesson_path(t).exists():
        return t
    n = 2
    while lesson_path(f"{t}-{n}").exists():
        n += 1
    return f"{t}-{n}"


# ---------------------------------------------------------------- explain / writing

EXPLAIN_SYSTEM = "You are a patient Mandarin tutor for an English-speaking beginner. Output ONLY JSON, no code fences."


def explain_sentence(hanzi, pinyin, english):
    key = "s||" + norm(hanzi)
    con = db()
    row = con.execute("SELECT value FROM explain_cache WHERE key=?", (key,)).fetchone()
    if row:
        return json.loads(row["value"])
    res = ask_claude(
        f"""Break down this Mandarin sentence for a beginner.
Characters: {hanzi}
Pinyin: {pinyin}
Translation: {english}
Return JSON: {{"structure": "the sentence pattern in 1 line, e.g. Subject + 在 + place + verb", "explanation": "2-4 short sentences in English on how it's built and any particle/tone-sandhi to notice", "similar": [{{"h": "a similar simple sentence", "p": "pinyin", "en": "English"}}]}}
Give 2 similar sentences.""", EXPLAIN_SYSTEM, config()["quick_model"])
    con.execute("INSERT OR REPLACE INTO explain_cache VALUES(?,?)", (key, json.dumps(res, ensure_ascii=False)))
    con.commit()
    return res


WRITING_SYSTEM = "You are a warm, encouraging Mandarin tutor for an English-speaking beginner. Output ONLY JSON, no code fences."


def check_writing(prompt, answer):
    return ask_claude(
        f"""Task given to the learner: "{prompt}"
Learner's answer (may be pinyin with tone marks, tone numbers, no tones at all, or characters): "{answer}"

Correct it kindly. Don't penalise missing tone marks harshly — just show the right tones. Keep it short.
Return JSON: {{
 "corrected": {{"h": "corrected sentence in characters", "p": "pinyin with tone marks"}},
 "casual": {{"h": "how Xiǎoyǔ would casually say it", "p": "pinyin"}},
 "notes": [{{"original": "...", "fix": "...", "why": "short English explanation"}}],
 "praise": "one short encouraging sentence in English (may include a tiny bit of Chinese with pinyin)"
}}
If it's correct, return an empty notes list.""", WRITING_SYSTEM)


# ---------------------------------------------------------------- audio

def tts_text(line):
    return "".join(t.get("h", "") for t in line["tokens"])


def make_audio(lesson, lesson_id):
    """With "voice": "kokoro", render each line to data/audio/<lesson id>/<n>.wav using tts/ (local).
    Failures are logged, never fatal: the page falls back to the Mac's voice for any line without a file."""
    cfg = config()
    py = TTS / ".venv" / "bin" / "python"
    if cfg["voice"] != "kokoro" or not py.exists():
        return
    request = {"voices": cfg["kokoro_voices"], "default": cfg["kokoro_default"],
               "lines": [{"speaker": l.get("speaker", ""), "text": tts_text(l)} for l in lesson["lines"]]}
    espeak = next((p for p in ("/opt/homebrew/lib/libespeak-ng.dylib", "/usr/local/lib/libespeak-ng.dylib")
                   if Path(p).exists()), "/opt/homebrew/lib/libespeak-ng.dylib")  # Apple Silicon / Intel Homebrew
    env = dict(os.environ, HF_HUB_OFFLINE="1", PHONEMIZER_ESPEAK_LIBRARY=espeak)
    env["PATH"] = "/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:" + env.get("PATH", "")
    try:
        out = subprocess.run([str(py), str(TTS / "speak.py"), cfg["kokoro_lang"], str(AUDIO / lesson_id)],
                             input=json.dumps(request, ensure_ascii=False), capture_output=True, text=True,
                             timeout=600, env=env)
        if out.returncode != 0:
            print(f"audio failed for {lesson_id}: {out.stderr.strip()[-400:]}")
    except Exception as e:
        print(f"audio failed for {lesson_id}: {e}")


def audio_lines(lesson_id, n):
    return [(AUDIO / lesson_id / f"{i}.wav").exists() for i in range(n)]
