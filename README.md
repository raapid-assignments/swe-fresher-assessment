# Clinical Condition Extractor: Take-home Assessment

Welcome, and thanks for taking the time. This exercise is a small, realistic slice of the work we do: turning messy clinical text into structured data, safely and fast.

- **Time:** about 3 hours of focused work. Please do not spend much more.
- **AI tools are allowed and expected.** Use whatever assistants you normally use. We care about how you use them: tell us in `AI_LOG.md`.
- **Not finishing everything is expected.** Prioritize, and document what you skipped and why in `DECISIONS.md`.
- **All data is synthetic.** No real patients appear anywhere in this repository.

Shortlisted candidates are invited to a **45 minute live session** where we pair with you on your own code: you walk us through it and make a small change together. Write code you are comfortable changing.

---

## 1. The task

The starter code in `extractor/` reads clinical notes (`notes/*.txt`), finds mentions of known conditions (`data/conditions.csv`), and writes one JSON file per note. It runs on the samples, but it is incomplete, it has defects, and it is far too slow. Treat the starter code and its tests as you would a colleague's unreviewed work.

| Part | Weight | What to do |
|---|---|---|
| A. Extraction | ~60% | Make the output follow the rules in sections 4 to 7 exactly. |
| B. PHI-safe logging | ~20% | Make sure no protected health information reaches the logs (section 8). |
| C. Quality and performance | ~20% | Find and fix what is broken, and meet the performance target (section 9). |

Beyond the tests in `tests/`, we run our own test suite against your code after you submit, so follow the written rules rather than only the visible tests. We also read your code, your commit history, `DECISIONS.md` and `AI_LOG.md`.

---

## 2. Setup

Requirements: Python 3.11 or newer, standard library only (plus `pytest` for tests). Everything runs offline: no Docker, database, cloud service or API key.

```bash
git clone <this repository> && cd <repository folder>
python3 -m venv .venv
source .venv/bin/activate            # Windows: .venv\Scripts\activate
pip install -r requirements.txt

python -m pytest                     # visible tests
python -m extractor run notes/ --out results/
```

**Windows notes**

- Use `py -3.11 -m venv .venv` (or newer) and `.venv\Scripts\activate`.
- Some notes use CRLF line endings on purpose and offsets depend on the exact bytes. The repository's `.gitattributes` stops git from converting them; do not change `core.autocrlf` for this repo, and make sure your editor does not "fix" line endings in `notes/`.
- Run commands from the repository root so `python -m extractor` finds the package.

---

## 3. Interface contract (do not change these signatures)

Our tests import these directly. You may add modules, functions and options, but keep these working:

```python
extractor.conditions.load_conditions(path: str | Path = DEFAULT_PATH) -> list[Condition]
extractor.extract.extract_note(raw: str, conditions: list[Condition] | None = None) -> list[dict]
extractor.header.parse_header(raw: str) -> dict
```

- `extract_note`: `raw` is the full file content, header included, exactly as stored on disk (CRLF preserved). Returns the output list (section 4) sorted by `evidence.start`.
- `parse_header`: returns a dict with keys `note_id, patient_name, mrn, dob, ssn, phone, email, date_format, date_of_service`. `dob` and `date_of_service` are `datetime.date` (or `None`, see section 7). Missing fields are `None`.

Command line:

```bash
python -m extractor run NOTES_DIR --out OUT_DIR [--log-level DEBUG|INFO|WARNING|ERROR]
```

- Reads every `NOTES_DIR/*.txt`.
- Writes `OUT_DIR/<note_id>.json` (the output list for that note) and `OUT_DIR/manifest.json`.
- Logs to stderr. The default level is INFO.

`manifest.json` is a list with one entry per note:

```json
[{"note_id": "N-000005", "date_of_service": "2026-08-22", "n_conditions": 19}]
```

`date_of_service` is an ISO date string, or `null` if it could not be parsed.

---

## 4. Output format

Each note's JSON file is a list, sorted by `evidence.start`, with one entry per mention (no de-duplication):

```json
{
  "condition": "Heart failure",
  "icd10": "I50.9",
  "status": "affirmed",
  "section": "hpi",
  "evidence": {"start": 13, "end": 16, "text": "CHF"}
}
```

- `condition`: the `condition` column of `data/conditions.csv`.
- `icd10`: normalized. Uppercase; if longer than 3 characters, a dot after the 3rd character (`E119` -> `E11.9`, `F32A` -> `F32.A`, `I10` stays `I10`).
- `status`: one of `affirmed`, `negated`, `uncertain`, `historical`, `family` (section 6).
- `section`: a canonical section name (section 5), or `unknown`.
- `evidence`: offsets into the raw file content, read with `open(path, encoding="utf-8", newline="")` (no newline translation, so CRLF counts as 2 characters). `end` is exclusive and `raw[start:end] == text` must hold.

### Matching rules

1. Case-insensitive.
2. Whole-token: a match must not be preceded or followed by a letter or digit (`DM` does not match inside `DMARD`; `febrile` does not match inside `afebrile`). Hyphens, slashes, parentheses and punctuation are boundaries.
3. A space inside a synonym matches one or more whitespace characters, including line breaks. The evidence text is the raw slice, so it may contain a line break.
4. No stemming: only listed forms match (`cough` does not match `coughing`).
5. Overlaps: leftmost-longest. Scanning left to right, take the longest synonym that starts at each position; matches never overlap. `iron deficiency anemia` yields only Iron deficiency anemia, not also Anemia.
6. Only the body is searched. The header block (section 7) is excluded, and section header labels are never mentions or cues.

---

## 5. Sections

Every mention gets the section it appears in. Canonical names:

`chief_complaint`, `hpi`, `pmh`, `psh`, `medications`, `allergies`, `family_history`, `social_history`, `ros`, `physical_exam`, `assessment_plan`

- **Header line.** A line is a section header when, after optional leading spaces or tabs, it starts with a header label (case-insensitive) followed by `:`, ` -`, or the end of the line (trailing spaces and tabs ignored).
- **Text on the same line.** Text may continue on the same line after the delimiter (`HPI: 65 yo M with ...`); it belongs to that section.
- **Label followed by other words.** A label followed by other words is not a header (`Family history of colon cancer.` is a sentence).
- **Label wording varies.** Wording, case and punctuation vary between notes; `notes/` contains every label variant used.
- **Before the first header.** Text after the header block and before the first section header has section `unknown`. There is no default section.

---

## 6. Status rules

### Cues

All cues are case-insensitive and whole-token (same boundary rule as synonyms). Whitespace inside a multi-word cue matches any whitespace run, including a line break.

| Status | Before the mention | After the mention |
|---|---|---|
| negated | `no`, `not`, `denies`, `denied`, `denying`, `negative for`, `without`, `free of`, `no evidence of`, `no history of`, `ruled out for` | `ruled out`, `was ruled out`, `has been ruled out` |
| uncertain | `possible`, `possibly`, `probable`, `suspected`, `concern for`, `r/o`, `rule out`, `cannot exclude`, `cannot rule out`, `?` touching the mention (`?PNA`) | `?` touching the mention (`sepsis?`), `cannot be excluded` |
| historical | `h/o`, `hx of`, `history of`, `s/p`, `status post`, `prior`, `previous`, `former`, `remote` | `resolved` |
| family | `mother`, `father`, `sister`, `brother`, `parents`, `grandmother`, `grandfather`, `maternal`, `paternal`, `family history of`, `FHx of` | none |

`?` is a cue only when it touches the mention with no space in between: `? PNA` is not a cue.

**Pseudo-negations.** A negation cue inside one of these phrases does not negate: `no change in`, `no significant change in`, `no interval change in`, `no increase in`, `no worsening of`, `not only`, `gram negative`.

### Scope

- A cue before a mention applies to every mention after it, up to the next terminator.
- A cue after a mention applies to every mention before it, back to the previous terminator.
- **Terminators:**
  - punctuation: `.` `;` `:` `!` `?`
  - the words `but`, `however`, `although`, `though`, `except`, `aside from`, `apart from`
  - a blank line
  - a section header
  - a line that starts with a list marker (`- `, `* `, `1. `, `1) `)
- `?` always ends the scope after applying as a cue. Example: in `Early sepsis? Pneumonia last year, resolved.`, sepsis is uncertain and pneumonia is historical.
- A `.` between two digits (`101.4`) is a decimal point, not a terminator.
- A comma does **not** end scope, so `Denies chest pain, SOB, or fever.` negates all three.
- A single line break does **not** end scope (wrapped text).

### Choosing the final status

- In the `family_history` section, every mention is `family` unless it is negated.
- When several statuses apply: `negated` > `family` > `historical` > `uncertain` > `affirmed`.
- A mention with no cue is `affirmed`.

### Examples

| Text (section `hpi` unless noted) | Result |
|---|---|
| `No fever but has diabetes.` | Fever negated; Type 2 diabetes mellitus affirmed |
| `No change in CHF.` | Heart failure affirmed |
| `Pulmonary embolism was ruled out.` | negated |
| `r/o MI` / `s/p MI 2015.` | uncertain / historical |
| `Family history of colon cancer, colonoscopy due.` | family |
| `Patient's mother accompanies the patient; patient has asthma.` | Asthma affirmed |
| `No history of stroke.` | negated |
| `Mother with possible breast cancer.` | family |
| `FAMILY HISTORY` section: `Negative for colon cancer.` | negated |
| `PMH:` then lines `- s/p CVA (2019)` and `- htn` | Stroke historical; Essential hypertension affirmed |

---

## 7. Header block and dates

Each note starts with a header block: `Label: value` lines, followed by an empty line.

```
Note ID: N-000042
Patient Name: ...
MRN: ...
DOB: ...
SSN: ...
Phone: ...
Email: ...
Date format: DD/MM/YYYY
Date of Service: 02/11/2026
```

- **Date format.** `Date format` is `DD/MM/YYYY` or `MM/DD/YYYY`; it applies to `DOB` and `Date of Service`. When the line is absent, dates are `MM/DD/YYYY`. Note that the line comes after `DOB`.
- **Invalid dates.** A date that is not valid for the note's format is returned as `None`, with a WARNING log line that does not contain the value. Do not guess the other order.
- **No header block.** If text has no header block (for example a bare `"HPI: ..."` string passed to `extract_note`), all of it is body.

---

## 8. Part B: PHI-safe logging

The logs must never contain protected health information. Keep logging useful: one INFO line per note and one per mention, as the starter does.

Replace every occurrence with a typed token, in every log line at every level (including DEBUG and exception text):

| Field | Token | Forms that must be caught |
|---|---|---|
| SSN | `[SSN]` | `912-45-6789`, `912 45 6789`, `912456789` |
| MRN | `[MRN]` | the value anywhere; `MRN: 48201937` becomes `MRN: [MRN]` (the label stays) |
| Date of birth | `[DOB]` | as written (`14/03/1958`), unpadded (`14/3/1958`), ISO (`1958-03-14`), `datetime.date(1958, 3, 14)` |
| Date of service | `[DATE]` | as written, unpadded, ISO, `datetime.date(...)` |
| Phone | `[PHONE]` | `(312) 555-0142`, `312-555-0142`, `312.555.0142`, `312 555 0142`, `3125550142` |
| Email | `[EMAIL]` | any address |
| Patient name | `[NAME]` | full name as one token (`Maria Q. Hollis` -> `[NAME]`), first or last name alone, any case (`HOLLIS`); a lone middle initial is not masked |

The same values often appear in the note body (`Ms. Hollis`, `call back at 312 555 0142`), not only in the header.

These must stay visible:

- the log timestamp: never alter it, even when a masked date equals today
- `request_id`, `note_id`, level, logger name
- ICD-10 codes, condition names, status and section names
- the `Date format` hint
- clinical numbers (vitals such as `BP 142/88`, lab values)

Why typed tokens rather than partial masking (`***-**-6789`)? A partial value is still an identifier, and a typed token keeps the log debuggable.

---

## 9. Part C: quality and performance

- **Performance:** `python -m extractor run <folder> --out <folder>` must process 5,000 notes in under 30 seconds on a 4 vCPU Linux machine. Multiprocessing is allowed. To build a timing corpus:

  ```bash
  python tools/make_perf_corpus.py --n 5000 --out perf_corpus/
  time python -m extractor run perf_corpus/ --out results/
  ```

- **Correctness:** if code or a test disagrees with the rules in this README, the README wins. Fix what is wrong and say what you changed and why in `DECISIONS.md`.
- **Tests:** add tests for the behavior you fix or build.

---

## 10. What to submit

1. **Commit regularly** as you work, with messages that say why. Do not squash. Do not push anywhere; your local git history is part of the submission.
2. Fill in `AI_LOG.md` and `DECISIONS.md`.
3. Delete the `.venv` folder (and any `results/` or `perf_corpus/` folders).
4. Zip the **whole repository folder, including the `.git` folder** (its name starts with a dot, so some file browsers do not show it). **Name the zip exactly `<your-email>.zip`**, using the same email address you enter in the Form, for example `jane.doe@example.com.zip`.
   - macOS / Linux: `zip -r jane.doe@example.com.zip <repository folder>`, then check with `unzip -l jane.doe@example.com.zip | grep .git/HEAD`.
   - Windows (Command Prompt or PowerShell, Windows 10 or newer): `tar -a -c -f jane.doe@example.com.zip <repository folder>`, then check with `tar -tf jane.doe@example.com.zip | findstr .git/HEAD`. Avoid `Compress-Archive`, which leaves `.git` out.
5. Upload the zip at **https://docs.google.com/forms/d/e/1FAIpQLSeZvE6810cZ-g7xTQBwv3JkaJghG83xPHzKUKCOjJkRBBTNAA/viewform** before **Monday 30 November 2026, 09:00 IST**. The form closes at the deadline; late submissions are not accepted.

Questions about the task itself: make a reasonable assumption, write it down in `DECISIONS.md`, and move on. That is part of what we assess.
