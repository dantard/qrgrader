# QRGrader manual

QRGrader prints multiple-choice exams in which **every answer box is a small
Aztec code**. Students cross out the code of the answer they choose. You scan the
exams, and the program finds which codes are covered and computes the marks.

This manual follows the steps of a real exam. For installation see the
[README](../README.md); for sharing an exam through Google Drive see
[qrworkspace.md](qrworkspace.md).

## Contents

1. [Quick start](#1-quick-start)
2. [The workspace](#2-the-workspace)
3. [Writing the exam](#3-writing-the-exam)
4. [Grouped questions](#4-grouped-questions)
5. [Generating the exams](#5-generating-the-exams)
6. [Scanning](#6-scanning)
7. [Reviewing in the window](#7-reviewing-in-the-window)
8. [Results](#8-results)
9. [Google Sheets](#9-google-sheets)
10. [How marks are computed](#10-how-marks-are-computed)
11. [Files](#11-files)
12. [Problems and solutions](#12-problems-and-solutions)

---

## 1. Quick start

Try the whole process with simulated students before your first real exam:

```bash
qrworkspace -c -d 261217     # create the workspace, with a sample exam
cd qrgrading-261217
qrgenerator -n 5             # 5 different exams in generated/
qrscanner -S 5               # only for tests: marks them at random
qrscanner -p                 # read the scanned pages
qrgrader                     # review the marks in a window
qrscanner -q                 # marks table and corrected PDFs
```

With a real exam it is the same, but instead of `qrscanner -S` you print the
exams, the students do them, and you put the scanned PDFs in `scanned/`.

> **Never run `qrscanner -S` with real exams**: it empties `scanned/` first.

---

## 2. The workspace

Each exam lives in its own folder, `qrgrading-YYMMDD`. The number is normally the
date of the exam, and it is part of every code. Run all the commands **from inside
that folder**.

| Folder | What is in it |
|---|---|
| `source/` | `main.tex` (your exam) and `qrgrader.sty` (the style) |
| `generated/` | The exams to print, one PDF per student |
| `scanned/` | The scanned exams: you put them here |
| `data/` | Codes generated and detected. Do not edit it |
| `results/xls/` | Marks and tables |
| `results/pdf/` | Scanned exams, one PDF per student |
| `config/` | `config.yaml` (see [section 11](#11-files)) |

`qrworkspace -c` on a workspace that already exists **overwrites** `main.tex`,
`qrgrader.sty` and `config.yaml`.

---

## 3. Writing the exam

Edit `source/main.tex`. The one created with the workspace shows every kind of
question, so the easiest way is to change its texts. The minimum is:

```latex
\documentclass[a4paper, oneside]{article}
\usepackage[aztec]{qrgrader}
\qrgraderpagestyle{Physics I}{University}

\begin{document}
    \IDMatrix{0.6cm}{\uniqueid}{Student ID figure}{6}

    \begin{exam}[shuffle=all, encode=yes]

        \question[score=0.5, penalty=0.125, brief=sum]{1}
        {
        How much is $2+2$?}
        {4}
        {3}
        {5}
        {22}

    \end{exam}
\end{document}
```

- `\qrgraderpagestyle{centre}{left}` is the header of the page.
- `\IDMatrix{...}{\uniqueid}{label}{rows}` prints the boxes for the student ID. The
  last number is how many figures it has. The first one is not used.

### Drafts

With `\usepackage[aztec, draft]{qrgrader}` the document compiles much faster, but
the **codes are not printed**. Remove `draft` before generating the real exams.

### Options of the exam

They go in `\begin{exam}[...]`.

| Option | Values | Meaning |
|---|---|---|
| `shuffle` | `all`, `questions`, `answers`, `off` | What is put in a different order for each student |
| `style` | `matrix`, `list`, `horizontal` | Default layout of the answers |
| `encode` | `no`, `yes` | Disguise the answer letter inside the codes. **Use `yes`** in real exams, so that nobody can find the key by reading the codes with a phone |
| `showcorrect` | `no`, `yes` | Tick the right answers: for your own copy |
| `showbrief` | `no`, `yes` | Print the number and the `brief` of each question |
| `newpage` | number | Questions per page (100) |

A value that does not exist is an error when compiling.

### Closed questions

```latex
\question[options]{number}{stem}{answer a}{answer b}{answer c}{answer d}
```

There are always four answers. **The right one is the first**, unless you use
`correct`. They are shuffled when printing, so the first is fine.

| Option | Meaning |
|---|---|
| `score=0.5` | Points if it is right |
| `penalty=0.125` | Points subtracted if it is wrong. Write it without the minus sign |
| `brief=sum` | Short name, shown in the sheet |
| `correct=c` | The right answer is the third one |
| `style=list` | Layout, only for this question |

**Numbers:** from 1 to 99, each used once. Shuffled exams number the questions
1, 2, 3... for each student, so the number on paper is not the one you write.

### Open questions

```latex
\develquestion[score=1.5, brief=open1]{12}
{Title}
{Text of the question}
```

They start a new page and are marked by hand, with a rubric
([section 7](#open-questions-rubrics)). The `brief` is the name of the rubric, so it
must be different in each one.

### Useful commands

| Command | Use |
|---|---|
| `\wordingfig{before}{width=4cm}{file}{after}` | Figure inside a stem |
| `\responsefig{0.7}{file}` | Figure as an answer |
| `\usecode{name}` | Code listing saved before with `SaveVerbatim` |
| `\codebox{x = 1;while x:;...x = 0}` | Short code: `;` new line, `...` indent |
| `\wordingopn{a}{b}{c}` | Three parts in an open question |
| `\emptypage{90}{text}` | Extra page, for calculations |

Do not leave empty lines inside the questions: they can stop the compilation.

---

## 4. Grouped questions

Several questions about the same text, figure or code. **You only number the
group**:

```latex
\begin{questiongroup}[options]{number}{title}{common text}
    \sub[options]{stem}{answer a}{answer b}{answer c}{answer d}
    \sub[options]{stem}{answer a}{answer b}{answer c}{answer d}
\end{questiongroup}
```

On paper they are numbered 8, 8.1, 8.2... They always stay together, in the order
you write them. There are two ways to score a group.

### Independent questions

Each `\sub` has its own score, like any other question. Do not use `a=`.

```latex
\begin{questiongroup}[brief=code]{8}{Title}
{\codebox{x = 3;print(x)}}

    \sub[score=0.5, penalty=0.125]{What is printed?}
    {3}{x}{0}{Nothing}

    \sub[score=0.25]{What type is x?}
    {int}{str}{float}{list}

\end{questiongroup}
```

In the sheet they are the questions **8.1** and **8.2**.

### One score for the whole group

For chained problems, where the answers only make sense together. Use `a=`, and no
`score` or `penalty` in the `\sub`s.

```latex
\begin{questiongroup}[a=2, b=1, penalty=0.5, brief=fall]{9}{Title}
{A ball is dropped from a height of 20 m. Use $g=10$ m/s$^2$.}

    \sub{How long does it take to reach the ground?}
    {2 s}{4 s}{1 s}{20 s}

    \sub{What is its final speed?}
    {20 m/s}{40 m/s}{10 m/s}{2 m/s}

\end{questiongroup}
```

Write the answers **in columns**: all the first answers are one complete solution,
all the second ones another, and so on. Here the second column is what you get
with a wrong time but a right method, so it gives part of the score.

| The student marks | Score of the group | Here |
|---|---|---|
| The first answer in all of them | `a` | 2 |
| The second answer in all of them | `b` | 1 |
| The third answer in all of them | `c` (not given: same as the next row) | −0.5 |
| Anything else: a mixture, a double mark, the fourth answers | −`penalty` | −0.5 |
| **Any question not answered** | **0** | 0 |

- "First" and "second" are those of your `.tex`, even if they are shuffled on paper.
- The fourth answers are always wrong.
- A blank question gives 0 even if there are mistakes in the others.

In the sheet the group is one question, **9**. Its column D means "any other
combination", not that the student marked d.

### Options of the group

| Option | Meaning |
|---|---|
| `a`, `b`, `c`, `penalty` | Score of the whole group |
| `brief=code` | Name. Its questions are `code1`, `code2`... |
| `style` | Layout of all its questions |
| `ordered=no` | Shuffle also the questions inside the group |
| `newpage=no` | Do not start a new page |
| `shownum=no` | The group has no number, and its questions are numbered like the others |

`\sub` accepts the options of `\question`, and they have priority over those of the
group. In the `horizontal` style, `shownum=no` hides the number of one question and
`shownum=none` prints only its answers. To leave blank space at the end of group 8,
write `\vfillquestion[main=8]{2cm}` after it.

> **Do not add, remove or reorder the `\sub`s between printing and grading.** The
> codes need a number for each one. The program assigns them from 99 downwards, in
> the order of the file, so a change would give them different numbers from the ones
> on paper.

If one of those numbers, or that of a group, is also the number of another question,
the exam does not compile: `Number '8' is used twice`.

<details>
<summary>Old syntax, still valid</summary>

```latex
\mainquestion[a=2, b=1, penalty=0.5]{1001}{Title}{Text}
\question[main=1001, ordered=yes]{10}{stem}{a}{b}{c}{d}
\question[main=1001, ordered=yes]{11}{stem}{a}{b}{c}{d}
```

Each question needs its own number, and the group another one that is not used, up
to 9999. Without `a=`, the questions have independent scores.
</details>

---

## 5. Generating the exams

```bash
qrgenerator -n 60
```

It creates 60 different exams, `generated/261217001.pdf` to `261217060.pdf`.
**Generate all of them before printing**, with some to spare.

| Option | Meaning |
|---|---|
| `-n 60` | How many exams |
| `-j 8` | How many at the same time (4) |
| `-a -b 61 -n 10` | Add 10 more, starting at 61, and keep those already generated |
| `-P 8` | Keep only the exams with exactly 8 pages |
| `-T /dir/` | Folder for temporary files (`/tmp`). Use a full path: a relative one does not work |

Without `-a`, the exams in `generated/` are deleted first. Once you have printed
them, **do not generate them again** for that exam.

Before printing, check that:

- [ ] `draft` is not in `main.tex`, and you can see the codes.
- [ ] `encode=yes` and `showcorrect=no`.
- [ ] `results/xls/<date>_questions.csv` has the right scores.
- [ ] One printed exam, marked and scanned, gives the expected mark.

**What to tell the students:** cross out the code with a pen, inside the box. Codes
cannot be erased. To change an answer, mark the new one too and write "NO" beside
the wrong one. You will fix it later in the window.

---

## 6. Scanning

Scan at **400 dpi**, in colour, and put the PDFs in `scanned/`. They can be one file
or several, and the pages can be in any order or upside down. Then:

```bash
qrscanner -p
```

It finds the marks and the student IDs, and creates a PDF for each student in
`results/pdf/`.

| Option | Meaning |
|---|---|
| `-p` | Read everything. The same as `-s -n -e` |
| `-q` | Create the results. The same as `-n -r -t -a` |
| `-j 8` | Pages at the same time (4) |
| `-d 300` | Resolution, if you did not scan at 400 |
| `-C` | PDFs with a password in `results/encrypted/`. The passwords are in `results/xls/<date>_password.csv` |

> `qrscanner -p` reads everything again and **loses the corrections you have made in
> the window**. To update only the results, use `qrscanner -q`.

---

## 7. Reviewing in the window

```bash
qrgrader
```

On the left is the list of exams with their marks; in the middle, the exam; on the
right, the scores.

| Colour of a box | Meaning |
|---|---|
| Green | Marked and right |
| Red | Marked and wrong |
| Yellow | Two or more marks in the same question |
| Cyan | You have removed the mark |
| Magenta | Figure of the student ID |

In a group with one score, all its marks are green if the group gets a positive
score, and red if not. An incomplete group is red, because it is worth 0.

**Double-click a box** to add or remove its mark. The score changes at once and it is
saved. In the list, a number in the `!` column is how many questions have a double
mark, and a letter (A, B...) how many boxes you have changed.

| Key | Action |
|---|---|
| `Ctrl+F` | Find a student by name or ID |
| `Esc` | Next exam with double marks, or the next one if there are none |
| `Ctrl+A` | Turn on or off going to the next exam when there are no double marks left |
| `Ctrl++`, `Ctrl+-` | Zoom |
| `Ctrl+M` | Change how the pages are arranged |
| `Ctrl+L` | Lock or unlock the rubrics |

**Rotating a page:** right-click it and choose *Rotate Page Right* or *Rotate Page
Left*. It rotates that page in **all the exams** and it is remembered. The PDF files
do not change.

**File → Export** saves the marks in `results/xls/<date>_export.csv`, and
**File → Graphs** shows their distribution.

### Open questions: rubrics

`qrgenerator` creates an empty rubric for each open question: `open1.scm`,
`open2.scm`... Open the window with the ones you want to mark:

```bash
qrgrader -s open1 open2
```

Each rubric is a tab on the right. Right-click on it to add buttons (*Add Button*),
which are the points you give, or to change its page and weight (*Edit Rubric
Config*).

| Option | Meaning |
|---|---|
| `-s name` | Rubrics to open |
| `-c` | Create the rubric if it does not exist |
| `-r` | Exams in random order |
| `-l` | Start with the rubrics locked |

---

## 8. Results

When there are no double marks left:

```bash
qrscanner -q
```

- **`results/xls/<date>_table.csv`** has the marks of everybody. It is a sheet with
  formulas, made for Google Sheets.
- **`results/pdf/`**: the marks are drawn on each exam in green and red, so that you
  can give it to the student.

Run it again whenever you correct something in the window.

### Names of the students

Put the list in `results/xls/<date>_data.csv`, separated by **tabs**, with this first
row:

```
NIA	NAME	GROUP
123456	Surname, Name	1
```

`NIA` is the student ID. The window and the sheet will then show names and groups.

---

## 9. Google Sheets

```bash
qrsheets -w "Workbook name" -u results/xls/261217_table.csv
```

The sheet gets the name of the file. You can save the name of the workbook in
`config/config.yaml` (`workbook:`) and leave out `-w`. The first time it asks for the
QRGrader password and for permission in your Google account.

| Column | Meaning |
|---|---|
| EXAM, # | Exam |
| NIA, NAME, SEC | Student ID, name and group |
| Q | Closed questions. Never below 0 |
| O | Open questions |
| T | Total |
| The rest | Four columns (A–D) for each closed question, 1 if it is marked, and one for each open question |

The rows at the top are the `brief`, the number of the question, the letter and the
points of each answer. **You can change the points there** and the totals are
computed again.

For the open questions to appear, upload their rubrics too, with the *Upload* button
of each one.

---

## 10. How marks are computed

1. Each marked answer adds its points: `score` if it is right, −`penalty` if not.
2. A blank question adds 0.
3. A question with two marks adds both. Fix them in the window before getting the
   results.
4. A group with one score adds only the score in the table of
   [section 4](#one-score-for-the-whole-group).
5. If the total of the closed questions is negative, it is 0.

A code that the scanner cannot read counts as marked, because a crossed-out code
cannot be read. So a stain or a fold over a box looks like a mark: you will usually
see it as a double mark in the window.

---

## 11. Files

### `results/xls/<date>_questions.csv`

Created by `qrgenerator` from the `.tex`. Columns separated by tabs:

```
ID   TYPE  A     B       C       D       BRIEF   MAIN
7    Q     0.5   -0.125  -0.125  -0.125  sum     7
99   Q     0.5   -0.125  -0.125  -0.125  code1   8
98   Q     0.25  0       0       0       code2   8
9    M     2     1       -0.5    -0.5    fall    9
97   G     0     0       0       0       fall1   9
96   G     0     0       0       0       fall2   9
12   O     1.5   0       0       0       open1   12
```

| Type | Meaning |
|---|---|
| `Q` | Closed question |
| `O` | Open question |
| `M` | Group with one score. It has the points |
| `G` | Question of one of those groups. It has no points of its own |

`MAIN` is the number of the group, or that of the question itself if it has none. The
high numbers (99, 98...) are the ones assigned to the `\sub`s. Files without the
`MAIN` column also work.

### `config/config.yaml`

```yaml
workbook: "Workbook name"   # for Google Sheets
rotations:                  # rotated pages, written by the window
  4: 90
```

The other keys are for sharing the workspace: see [qrworkspace.md](qrworkspace.md).

### Others

| File | What it has |
|---|---|
| `data/<date>_generated.csv` | All the codes printed and their position. **Without it you cannot grade** |
| `data/<date>_detected.csv` | The codes found and which ones are marked |
| `data/<date>_changed.csv` | The boxes changed in the window |
| `results/xls/<date>_nia.csv` | Student ID of each exam |
| `results/xls/<date>_raw.csv` | Marks with no header: one row per exam, 0 or 1 per box |

Keep a copy of the whole workspace until the marks are final.

---

## 12. Problems and solutions

| Problem | Solution |
|---|---|
| `must be run from a workspace directory` | Go into the folder `qrgrading-YYMMDD` |
| `Done (0 exams generated)` | There is an error in the `.tex`. Compile `main.tex` on its own to see it |
| `Number '8' is used twice` | A question has the number of a group, or one of those assigned to the `\sub`s (from 99 downwards) |
| `Option 'a' is needed to give a score to group` | There is `b`, `c` or `penalty` without `a` in the group |
| `cannot have score or penalty: its group is graded as a whole` | Remove `score` and `penalty` from the `\sub`, or `a=` from the group |
| `WARNING: Multiple questions with same id` | Two questions have the same number. Change it **before printing** |
| The PDFs have empty boxes instead of codes | Remove `draft` |
| `_detected.csv not found` | Run `qrscanner -p` first |
| The codes of an exam do not match the results | The exam was generated again, or the `.tex` was changed, after printing |
| An exam has `?` in the list | Its student ID is not in `data.csv`, or is badly marked |
| `#NAME?` in the sheet | The formulas are for Google Sheets. They do not work in LibreOffice |
