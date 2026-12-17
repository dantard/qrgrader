# QRGrader manual

This is a guide for teachers. It explains how to prepare a multiple-choice exam, print
a different copy for each student, and have the computer grade the scanned copies.

You need to know a little LaTeX (enough to change the text of an existing document)
and how to type commands in a terminal. You do not need to know how to program.

**If it is your first time**, read chapters 1 and 2 and do what chapter 2 says. It takes
about ten minutes, and after it the rest will be much easier to follow.

| Chapter | Read it when |
|---|---|
| [1. How it works](#1-how-it-works) | Always: it is the idea behind everything else |
| [2. Your first exam, with pretend students](#2-your-first-exam-with-pretend-students) | You have never used QRGrader |
| [3. Writing your exam](#3-writing-your-exam) | You are preparing the questions |
| [4. Groups of questions](#4-groups-of-questions) | Several questions share a text, a figure or some code |
| [5. Generating and printing](#5-generating-and-printing) | The questions are ready |
| [6. The day of the exam](#6-the-day-of-the-exam) | You want to know what to tell the students |
| [7. Scanning](#7-scanning) | The students have finished |
| [8. Reviewing the exams](#8-reviewing-the-exams) | The computer has read the exams |
| [9. Grading open questions](#9-grading-open-questions) | Your exam has written questions |
| [10. Getting the marks](#10-getting-the-marks) | Everything is reviewed |
| [11. When something goes wrong](#11-when-something-goes-wrong) | You see an error |
| [12. Reference](#12-reference) | You are looking for one option or one file |

To install the program, see the [README](../README.md).

---

## 1. How it works

This is the first page of an exam:

<img src="images/exam-page.png" width="480" alt="First page of an exam: a table of codes for the student ID and four questions, with a small square code beside each answer"/>

Beside each answer there is a small square code. They all look alike, but each one is
different: it says *"this is exam 5, question 2, answer b"*.

The student answers by **crossing out the code** of the answer with a pen. A crossed-out
code cannot be read any more, and that is the trick: the computer knows which codes it
printed on each page, so when it looks at the scanned page and **one is missing, that is
the answer the student chose**.

Because each code carries its own identity:

- Every student can have the questions and the answers in a different order.
- You can scan the pages in any order, and even upside down.
- The student writes their ID number in the same way, crossing out one code for each
  figure in the table at the top.

The work always follows the same six steps:

```
 write  →  generate  →  print and hold the exam  →  scan  →  review  →  get the marks
```

### Words used in this manual

| Word | Meaning |
|---|---|
| **Workspace** | The folder with everything about one exam |
| **Copy** | The exam of one student. Each copy has a number, such as `261217005` |
| **Stem** | The text of a question, without its answers |
| **Key** | The right answer |
| **Closed question** | A question with four answers to choose from |
| **Open question** | A question that the student answers by writing. You grade it yourself |

---

## 2. Your first exam, with pretend students

In this chapter you will go through the whole process without printing anything. The
program creates a sample exam, and then it pretends to be the students and marks answers
at random.

### Step 1. Create the workspace

Open a terminal in the folder where you keep your exams and type:

```bash
qrworkspace -c -d 261217
```

`261217` is the date of the exam: year, month and day (17 December 2026). The program
answers:

```
Workspace qrgrading-261217 created successfully.
```

There is now a new folder called `qrgrading-261217`. Go into it:

```bash
cd qrgrading-261217
```

> All the commands from here on must be typed **inside this folder**. If you open another
> terminal, go into it again first.

Inside you will find several folders. Only two matter for now: `source`, where the exam
is written (`main.tex`), and `generated`, still empty, where the copies will appear.

### Step 2. Generate five copies

```bash
qrgenerator -n 5
```

After a few seconds you will have five PDF files in `generated`: `261217001.pdf` to
`261217005.pdf`. Open one or two. They are what you would print.

The sample exam is not shuffled, so that you can compare it with `main.tex`. The five
copies look the same, but their codes are different.

### Step 3. Pretend to be the students

```bash
qrscanner -S 5
```

This takes the five copies, crosses out answers at random and saves them in `scanned`,
as if they came from the scanner.

> **Use this command only for practising.** It deletes whatever is in `scanned` before
> starting. With a real exam you would lose your scanned files.

### Step 4. Read the exams

```bash
qrscanner -p
```

The computer looks at each page and finds which codes are crossed out. It shows its
progress, and finishes with `All done :)`.

### Step 5. Look at the result

```bash
qrgrader
```

A window opens with the list of copies on the left and the exam in the middle. Right
answers have a green frame and wrong ones a red frame. Click on another copy in the list
to see it. Close the window when you have finished looking.

### Step 6. Get the marks

```bash
qrscanner -q
```

Now there are two new things in the `results` folder:

- `results/pdf` has the five exams **corrected**, with the green and red frames drawn.
- `results/xls/261217_table.csv` has the **marks** of everybody.

That is the whole process. With real students, the only difference is step 3: instead of
pretending, you print the copies, hold the exam and scan the pages.

---

## 3. Writing your exam

The exam is written in `source/main.tex`. Do not start from an empty page: the sample
that comes with the workspace has one example of every kind of question, with comments.
**Change its texts and delete what you do not need.**

### The parts of the file

```latex
\documentclass[a4paper, oneside]{article}
\usepackage[aztec]{qrgrader}

\qrgraderpagestyle{Physics I}{University}             % header: centre and left

\begin{document}

    Name: \hrulefill

    \IDMatrix{0.6cm}{\uniqueid}{Student ID figure}{6} % boxes for the student ID

    \begin{exam}[shuffle=all, encode=yes]

        % ... the questions go here ...

    \end{exam}

\end{document}
```

Normally you only change three things outside the questions: the two texts of the header,
and the last number of `\IDMatrix`, which is **how many figures the student ID has** in
your university (6 in this example). Leave the rest as it is.

### A question

```latex
\question[score=0.5, penalty=0.125, brief=sum]{1}
{
How much is $2+2$?}
{4}
{3}
{5}
{22}
```

Piece by piece:

| Piece | What it is |
|---|---|
| `score=0.5` | Points if the student is right |
| `penalty=0.125` | Points **subtracted** if the student is wrong. If you do not write it, wrong answers do not subtract |
| `brief=sum` | A short name, so that you can recognise the question in the sheet of marks |
| `{1}` | The number of the question |
| `{ How much is... }` | The stem |
| `{4} {3} {5} {22}` | The four answers. **The first one is the right one** |

It looks strange to always put the right answer first, but the program shuffles the
answers when it prints each copy (`shuffle=all`), so the students never notice. It is the
easiest way of not making mistakes. If you prefer another position, say which one:
`correct=c` means that the third answer is the right one.

There must always be four answers.

**About the numbers.** Each question needs a different number, from 1 to 99. It is the
number you will see in the sheet of marks. On paper, the questions of each copy are
numbered 1, 2, 3... in the order in which they appear, so question 7 of your file may be
number 3 for one student and number 12 for another.

**About the penalty.** With four answers, a student who answers at random is right one
time out of four. To make guessing worth nothing on average, the penalty should be a
third of the score: for example `score=0.6, penalty=0.2`.

### How the answers are placed

There are three layouts, and you can see them in the picture of chapter 1:

| Layout | Good for | In the picture |
|---|---|---|
| `matrix` | Answers of a few words, in two columns | Question 1 |
| `horizontal` | Very short answers, all in one line | Question 2 |
| `list` | Long answers, one under another | Question 3 |

Choose the one for the whole exam in `\begin{exam}[style=matrix]`, and change it in the
questions that need it with `\question[style=list, ...]`.

### Pictures and code

For a picture **in the stem**, use `\wordingfig` with the text before it, its size, the
name of the file and the text after it:

```latex
\question[score=0.5, brief=circuit]{4}
{\wordingfig{Look at this circuit:}{width=4cm}{circuit.png}{Which is its total resistance?}}
{10 $\Omega$}
{20 $\Omega$}
{5 $\Omega$}
{0 $\Omega$}
```

For pictures **as answers**, use `\responsefig` with a size between 0 and 1:
`{\responsefig{0.7}{graph1.png}}`. Put the picture files in the `source` folder.

For a few lines of **code**, use `\codebox`. Write `;` where a new line starts, and `...`
to indent:

```latex
\codebox{x = 3;while x > 0:;...print(x);...x = x - 1}
```

For longer code, see `\usecode` in the sample exam.

### Open questions

The student answers in writing, on a page of their own:

```latex
\develquestion[score=1.5, brief=lists]{12}
{Lists and dictionaries}
{Explain the difference between a list and a dictionary, with an example of each one.}
```

Here `brief` is more important than in the other questions: it is the name you will use
when you grade it ([chapter 9](#9-grading-open-questions)). Use a different one in each
open question.

### One file for each question

You can keep your questions in separate files, like a question bank, and choose which ones
go in each exam. Put them in a folder inside `source`, for example `quiz`. This would be
`quiz/sum.tex`:

```latex
\question[score=0.5, penalty=0.125, brief=\brief]{\quid}
{
How much is $2+2$?}
{4}
{3}
{5}
{22}
```

Write `\quid` and `\brief` exactly like that. The program replaces them with the number of
the question and the name of the file (`sum`). Then, load the files in `main.tex`, without
`.tex`:

```latex
\addquestion{quiz/sum}
\addquestion{quiz/average}
```

The first one is question 1, the second one is question 2, and so on. A file can also have
an open question or a whole [group](#4-groups-of-questions), with `\quid` as its number.

- Once the exam is printed, do not add, remove or reorder these lines: the numbers would
  change, and the answers would be graded as those of other questions.
- If you also have questions in `main.tex`, give them numbers that are not used by the
  files, or write `\setcounter{qnc}{20}` before the first `\addquestion` to start in 21.
- Figures are looked for from `source`: write `quiz/photo.png`, not `photo.png`.

The sample exam has an example of a question and another one of a group.

### The options of the exam

They go in `\begin{exam}[...]`, separated by commas.

- **`shuffle=all`** puts the questions and the answers in a different order in each copy.
  With `questions` or `answers` only those are shuffled, and with `off` nothing is. Open
  questions always go at the end.
- **`encode=yes`** protects the exam. Without it, the code of an answer says "answer a",
  and a student with a phone could find out which answers you wrote first. With it, the
  letter is disguised. **Always use it in a real exam.**
- **`showcorrect=yes`** prints a tick beside the right answers. It is useful to check the
  exam yourself. Remove it afterwards!
- **`showbrief=yes`** prints the number and short name of each question, also for you.

### Seeing how it looks

While you are writing, compile `main.tex` as any other LaTeX document, with `xelatex`.
Printing the codes is slow, so you can leave them out by adding `draft`:

```latex
\usepackage[aztec, draft]{qrgrader}
```

The codes are then empty squares. **Remember to remove `draft` before generating the real
copies**: an exam with empty squares cannot be graded.

---

## 4. Groups of questions

Sometimes several questions share the same introduction: a text, a figure, a problem, a
piece of code. They must be printed together and in order, right after the introduction.
That is a group.

In a group **only the group has a number**. On paper, if the group is number 8, its
questions are 8.1, 8.2, 8.3... You write each of them with `\sub`, which is like
`\question` but without a number.

There are two kinds, depending on how you want to grade them. Ask yourself:

> *If a student gets the first question wrong and the second one right, do they deserve
> the points of the second one?*
>
> - **Yes** → the questions are independent: [first kind](#first-kind-each-question-has-its-own-score).
> - **No, it only makes sense if everything fits together** → [second kind](#second-kind-one-score-for-the-whole-group).

### First kind: each question has its own score

```latex
\begin{questiongroup}[brief=code]{8}
{The following questions refer to this code}
{\codebox{x = 3;while x > 0:;...print(x);...x = x - 1;print("end")}}

    \sub[score=0.5, penalty=0.125]{How many lines are printed in total?}
    {4}{3}{2}{It never ends}

    \sub[score=0.5, penalty=0.125]{Which is the final value of x?}
    {0}{1}{3}{-1}

\end{questiongroup}
```

After `\begin{questiongroup}` come the number of the group (8), its title, and the
introduction shared by all the questions. Then, each `\sub` has its own score, its stem
and its four answers, the first one being the right one, as always.

This is a similar group of the sample exam, already corrected:

<img src="images/group-independent.png" width="560" alt="A group of questions about a piece of code. The first answer is wrong, in red, and the second one is right, in green"/>

The student was wrong in 10.1 and right in 10.2: −0.125 and +0.5. Each question counts on
its own, exactly as if they were not in a group.

In the sheet of marks, the questions of group 8 appear as **8.1** and **8.2**.

### Second kind: one score for the whole group

Think of this problem: *a ball is dropped from 20 m*. You ask for the time, then the
speed, then the energy. Each result is used in the next question, so what you really want
to grade is **the whole solution**, not each number.

Moreover, a student who calculates a wrong time but does the rest properly deserves
something. This kind of group can do that.

The idea is to **write the answers in columns**. Each column is the solution of one
student, from beginning to end:

| | 1st answer: all correct | 2nd answer: wrong time, the rest done well | 3rd answer | 4th answer |
|---|---|---|---|---|
| Time | 2 s | 4 s | 1 s | 20 s |
| Speed | 20 m/s | 40 m/s | 10 m/s | 2 m/s |
| Energy | 200 J | 800 J | 50 J | 20 J |

Then you give points to the columns. `a` is the first one, `b` the second one and `c` the
third one:

```latex
\begin{questiongroup}[a=2, b=1, penalty=0.5, brief=fall]{9}
{Free fall}
{A ball of 1 kg is dropped from a height of 20 m. Use $g=10$ m/s$^2$.}

    \sub{How long does it take to reach the ground?}
    {2 s}{4 s}{1 s}{20 s}

    \sub{With that time, which is its final speed?}
    {20 m/s}{40 m/s}{10 m/s}{2 m/s}

    \sub{With that speed, which is its final kinetic energy?}
    {200 J}{800 J}{50 J}{20 J}

\end{questiongroup}
```

It reads: *2 points for the first column, 1 point for the second one, and −0.5 for
anything else*. The `\sub`s have no score, because the score belongs to the group.

Let us see what five students would get:

| Time | Speed | Energy | Score | Why |
|---|---|---|---|---|
| 2 s | 20 m/s | 200 J | **2** | The whole first column |
| 4 s | 40 m/s | 800 J | **1** | The whole second column: a wrong time, but a coherent solution |
| 1 s | 10 m/s | 50 J | **−0.5** | The whole third column, but we have not given it points (there is no `c=`) |
| 2 s | 40 m/s | 200 J | **−0.5** | It mixes columns, so the solution is not coherent |
| 2 s | 20 m/s | *blank* | **0** | If any question is not answered, the group counts as not answered |

On the corrected exam, the whole group is green or the whole group is red. On the left is
the first student, and on the right the fourth one, who loses the group because of a
single answer:

| 2 points | −0.5 points |
|---|---|
| <img src="images/group-one-score-right.png" width="400" alt="The three answers of the first column, all in green"/> | <img src="images/group-one-score-mixed.png" width="400" alt="Two answers of the first column and one of the second one, all in red"/> |

Some details:

- "First" and "second" mean the order **in your file**. On paper the answers are shuffled,
  and the program takes that into account.
- The fourth column is always wrong. Use it for an absurd solution.
- If a student crosses out two answers in the same question, the group counts as a
  mixture: −0.5.
- As students cannot guess this rule, **explain it in the title** of the group, for example
  "All the questions must be answered, and the results must be coherent".

In the sheet of marks, the whole group is just one question: **9**.

### Once the exam is printed, do not touch the `\sub`s

Each question needs a number inside its codes. As you do not write one for the `\sub`s,
the program chooses it: the first `\sub` of the file is 99, the second one 98, and so on.

If you print the exam and *then* add, delete or change the order of the `\sub`s in
`main.tex`, those numbers change, but the ones on the paper do not. The program would then
grade one question as if it were another. You can safely do it **before** printing.

You will only see those numbers in one place, the file `questions.csv`. You cannot use
the same ones in other questions, but if it ever happens, LaTeX stops and says so.

### A question without stem

Sometimes the introduction of the group already asks the question, and you only want the
boxes with the answers. Use `shownum=none` and leave the stem empty:

```latex
\sub[score=0.5, shownum=none]{}{Yes}{No}{Sometimes}{It depends}
```

The number (8.1), the score and the stem are not printed. The question still exists: it is
graded, and in the sheet of marks it keeps its number. The next one will be 8.2. As the
student cannot see the score, say it in the introduction.

If you only want to hide the number, use `shownum=no`.

### Other things you can do with a group

Write these options in `\begin{questiongroup}[...]`:

- `style=horizontal` gives that layout to all the questions of the group.
- `compact=yes` puts the questions close together. Normally they are spread out to fill the
  page. If the group does not fit on a page, it continues on the next one, but a question
  is never separated from its answers.
- `together=yes` keeps the group on one page: if it does not fit in what is left of the
  page, the whole group goes to the next one. Only a group longer than a page is split.
- `newpage=yes` always starts the group on a new page. Normally it continues on the same one.
- `ordered=no` also shuffles the questions inside the group. Do not use it if one question
  needs the result of the previous one.
- `brief=code` gives names to the questions: `code1`, `code2`...

---

## 5. Generating and printing

When the exam is finished, generate one copy for each student, **and some extra ones** in
case somebody spoils theirs:

```bash
qrgenerator -n 60
```

The copies are in the `generated` folder. They are numbered, and the number is printed at
the top right of every page.

### Before printing, check this

- [ ] Open a copy. **Can you see the codes?** If there are empty squares, remove `draft`.
- [ ] Are there ticks beside the right answers? Remove `showcorrect=yes`.
- [ ] Is `encode=yes` there?
- [ ] Open `results/xls/261217_questions.csv` with a spreadsheet program. There is a line
      for each question with the points of its four answers. Are they right?
- [ ] **Do a real test.** Print one copy with the printer you are going to use, cross out
      some answers, scan it and follow chapters 7 to 10. Is the mark the one you expected?
      It is the best way to find a problem while there is still time.

After the test, empty the `scanned` folder.

### Never generate twice

**The copies you print and the files in the workspace must come from the same run of
`qrgenerator`.** If you generate again after printing, above all if you have changed
something in the exam, the program will no longer know what is on the paper.

### If you need more copies

You can *add* copies to the ones you have. Suppose that you have 60 and you want 10 more:

```bash
qrgenerator -a -b 61 -n 10
```

`-a` means "add": it keeps the copies you already have. `-b 61` says that the new ones
start at number 61. Do not change `main.tex` before doing it.

---

## 6. The day of the exam

Students need a pen, and instructions such as these:

> - Answer each question by **crossing out the code** of the answer you choose. Fill the
>   inside of the square well.
> - Write your ID number in the table of the first page: **one code in each row**.
> - Do not write on the other codes, nor on the ones in the corners of the pages.
> - **If you make a mistake**, cross out the new answer too, and write **NO** beside the
>   wrong one. Do not use correction fluid.

A crossed-out code cannot be recovered, so the last rule is the only way to change an
answer. The computer will warn you that there are two answers, and you will decide by
looking at the "NO" ([chapter 8](#a-student-changed-an-answer)).

---

## 7. Scanning

1. Scan all the pages **in colour and at 400 dpi**. The order does not matter, nor does it
   matter if a page is upside down. You can make one big PDF or several.
2. Put the PDF files in the `scanned` folder.
3. Type:

   ```bash
   qrscanner -p
   ```

It may take a while: the program tells you how many pages it has read and how much time is
left. When it finishes, `results/pdf` has one PDF for each student, with their pages in
order.

> **Do this only once.** If you run `qrscanner -p` again later, the program reads all the
> pages from the beginning, and **the corrections you have made by hand are lost**.

---

## 8. Reviewing the exams

The computer is not always right, and students change their minds. Before getting the
marks, have a look:

```bash
qrgrader
```

<img src="images/window.png" width="820" alt="The main window: list of copies on the left, miniatures and page in the middle, scores on the right"/>

On the left is the **list of copies**, with the mark of each one. In the middle, the
**exam** you have chosen. On the right, its **scores**: *Quiz* is the closed questions.
Below are the name and ID of the student.

The colour of each frame tells you what the computer has understood:

| Frame | Meaning |
|---|---|
| Green | Crossed out, and right |
| Red | Crossed out, and wrong |
| **Yellow** | **Two answers in the same question: you have to look at it** |
| Light blue | It was crossed out, but you have removed the mark |
| Pink | A figure of the student ID |

The tool for correcting is always the same: **double-click a square** to add or remove its
mark. The score changes at once, and it is saved without doing anything else.

### A student changed an answer

In the picture, copies 6 and 7 have a **1** in the `!` column: they have one question with
two answers. When you choose the copy, the window goes to that question, whose two answers
are in yellow.

Look for the one that says "NO" and double-click it. The yellow disappears, the
1 does too, and the score is the right one.

Press `Esc` to go to the next copy with this problem. When there is none left, you have
finished this part.

### The student ID is wrong

A `?` in the `!` column means that the ID is not in your list of students (see
[how to give it the list](#the-names-of-your-students)). Usually the student crossed out a
wrong figure. Look at the name written on the exam, double-click the name at the bottom of
the window and choose the right student.

### The computer has seen a mark that is not there

A stain or a fold over a code can make it impossible to read, so it counts as crossed
out. Double-click it to remove it.

### A page looks sideways

Right-click the page and choose *Rotate Page Right* or *Rotate Page Left*. That page is
then rotated in **all the copies**, and the program remembers it for the next time. It
only changes what you see: the PDF files stay as they were.

### Going faster

| Key | What it does |
|---|---|
| `Esc` | Next copy with two answers in a question (if there are none, next copy) |
| `Ctrl+A` | From now on, go to the next copy by itself when one has no double answers left. Press it again to stop |
| `Ctrl+F` | Find a student by name or ID |
| `Ctrl` and `+` / `-` | Bigger / smaller |
| `Ctrl+M` | Arrange the pages in another way |

---

## 9. Grading open questions

Skip this chapter if your exam only has closed questions.

You read and grade open questions yourself, but the window helps: instead of adding up
points by hand, you press buttons such as "Explains a list" or "Gives an example", and the
score is calculated. That set of buttons is called a **rubric**.

When you generated the copies, the program created an empty rubric for each open question,
with its `brief` as the name. For the question with `brief=open1` it is the file
`open1.scm`. Open the window with it:

```bash
qrgrader -s open1
```

If there are several, write them all: `qrgrader -s open1 open2`.

<img src="images/window-rubric.png" width="820" alt="The window with a rubric of three buttons on the right, two of them pressed"/>

On the right there is now a tab, `open1`, where the buttons will be.

### Preparing the rubric

You do this only once for each question. If you generate copies again, the program keeps
the rubrics that already have buttons. But if you change the score of the question in the
exam after that, change the weight of its rubric too.

1. Right-click on the empty space under *Upload* and choose **Edit Rubric Config**. Write
   the **page** where the question is, so that the window goes there by itself. The
   **weight** is the score of the whole question, and it already has the one you wrote in
   the exam.
2. Right-click again and choose **Add Button**. Give it a name, for example "Explains a
   list", and a **value**, which is how much it counts compared with the others.
3. Repeat step 2 for each thing you want to assess.

You do not need to make the values add up to the score of the question: the program does
the proportion. In the picture, the question is worth 1.5 and has three buttons of value 1.
Two of them are pressed, so the score is two thirds: 1.0.

If something can be *partly* right, write a number in **Steps**. With 2 steps, the button
can give 0, 50 or 100 %. In the picture, "Examples" is one of those: the box beside it
shows the percentage.

### Grading

Choose a copy, read the answer and press the buttons that apply. Then go to the next copy.
Everything is saved by itself. Copies not graded yet are in red in the list, and above it
you can see how many you have done.

---

## 10. Getting the marks

When there are no yellow frames left and the open questions are graded, type:

```bash
qrscanner -q
```

It draws the green and red frames on the exams of `results/pdf`, which you can show to
the students, and it creates the sheet of marks, `results/xls/261217_table.csv`.

You can run this command **as many times as you want**. If you correct something in the
window later, run it again. Remember: `-q` is the safe one; `-p` is the one that starts
from the beginning.

### The names of your students

The exam only has the ID of each student. To see names in the window and in the sheet,
give the program a list: a text file called `261217_data.csv` (with the date of your exam)
in `results/xls`. The first line must be exactly this one, and the columns are separated
with the **tab** key, not with spaces or commas:

```
NIA	NAME	GROUP
123456	García, Ana	1
234567	Pérez, Luis	2
```

`NIA` is the student ID. If you have the list in a spreadsheet, you can copy the three
columns and paste them into a text editor: the tabs are already there.

### Putting the sheet in Google Sheets

The sheet has formulas made for Google Sheets. In LibreOffice the totals appear as
`#NAME?`.

1. Create a workbook in Google Sheets, for example "Physics marks".
2. Type this, with the name of your workbook:

   ```bash
   qrsheets -w "Physics marks" -u results/xls/261217_table.csv
   ```

3. The first time it asks for the QRGrader password (ask the person who maintains the
   program) and for permission to use your Google account.

If your exam has open questions, upload them too: open the window with the rubrics, as in
chapter 9, and press the **Upload** button of each one. For that button to know the name of
the workbook, write it in `config/config.yaml`:

```yaml
workbook: "Physics marks"
```

### Understanding the sheet

There is a row for each student. This is a small example with three questions: question 7,
a group with one score, 8, and question 9.

| EXAM | NIA | NAME | Q | O | T | 7 A | 7 B | 7 C | 7 D | 8 A | 8 B | 8 C | 8 D | 9 A | 9 B | 9 C | 9 D |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| | | *points* | | | | 0.5 | −0.1 | −0.1 | −0.1 | 2 | 1 | −0.5 | −0.5 | 0.5 | −0.1 | −0.1 | −0.1 |
| 261217001 | 123456 | García, Ana | 2.4 | 0 | 2.4 | 1 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 1 | 0 | 0 |
| 261217002 | 234567 | Pérez, Luis | 0.5 | 0 | 0.5 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |

- **Q** is the total of the closed questions, **O** that of the open ones, and **T** the
  sum of both: the mark.
- Each closed question has four columns, with a **1** in the answer chosen by the student.
  The letters are those of your file, so A is the first answer you wrote, even if the
  student saw it in another position.
- The *points* row says how much each answer is worth.

Ana chose A in question 7 (0.5), got the whole first column in group 8 (2) and chose B in
question 9 (−0.1): 0.5 + 2 − 0.1 = 2.4. Luis only answered question 7.

In a group with one score, column D means "any other combination". It does not mean that
the student chose d.

**If a question turns out to be wrong**, you do not need to grade anything again: change
its points in the *points* row, and all the totals are recalculated. For example, to give
it to everybody who answered, write 0.5 in its four columns. The window and the corrected
PDFs do not know about this change.

### How the mark is calculated

1. Each answer adds its points, or subtracts them if it is wrong.
2. A question not answered adds nothing.
3. If a question still has two answers, both of them count. That is why you have to
   review them first.
4. If the closed questions add up to less than 0, they count as 0. The open ones are added
   afterwards.

---

## 11. When something goes wrong

### Writing and generating

**It says "must be run from a workspace directory".**
You are not inside the `qrgrading-...` folder. Go into it with `cd` and try again.

**It says "Done (0 exams generated)".**
There is a mistake in `main.tex`. Compile it on its own, with `xelatex main.tex` inside
`source`, and read the first line that starts with `!`.

**"Number '8' is used twice".**
A question has the same number as a group, or one of the numbers that the program gives to
the `\sub`s (99, 98, 97...). Change the number of that question.

**"Option 'a' is needed to give a score to group 8".**
The group has `b`, `c` or `penalty`, but not `a`. If you wanted one score for the whole
group, add `a=`. If not, remove those options and write the scores in each `\sub`.

**"Question 8.1 cannot have score or penalty".**
The group has `a=`, so the score belongs to the group. Remove `score` and `penalty` from
its `\sub`s.

**"WARNING: Multiple questions with same id".**
Two questions have the same number. It is only a warning, but the exam **cannot be graded
properly**: change one of them and generate again before printing.

**LaTeX stops with a strange error in a question.**
Look for an empty line inside the question, or for a missing `}`.

### Scanning and grading

**"file 261217_detected.csv not found".**
You have skipped a step: run `qrscanner -p` first.

**My corrections have disappeared.**
`qrscanner -p` was run again. Next time, use `qrscanner -q` after correcting.

**The marks make no sense: almost everybody is wrong.**
Probably the exam was changed or generated again after printing it. Recover the workspace
from a backup of the day you printed it. That is why you should **keep a copy of the whole
folder** as soon as you print.

**In the sheet, the marks of the open questions are 0.**
Their rubrics have not been uploaded. Press *Upload* in each one.

---

## 12. Reference

### `\begin{exam}[...]`

| Option | Values | If you do not write it |
|---|---|---|
| `shuffle` | `all`, `questions`, `answers`, `off` | `all` |
| `style` | `matrix`, `horizontal`, `list` | `list` |
| `encode` | `yes`, `no` | `no` |
| `showcorrect` | `yes`, `no` | `no` |
| `showbrief` | `yes`, `no` | `no` |
| `newpage` | Questions per page | 100 |

### `\question[...]{number}{stem}{a}{b}{c}{d}`

| Option | Meaning |
|---|---|
| `score` | Points if right |
| `penalty` | Points subtracted if wrong, without the minus sign |
| `brief` | Short name |
| `correct` | `a`, `b`, `c` or `d`. Normally `a` |
| `style` | Layout of this question |
| `shownum` | `no` does not print the number. `none` prints only the answers |

### `\begin{questiongroup}[...]{number}{title}{introduction}`

| Option | Meaning |
|---|---|
| `a`, `b`, `c` | Points of the first, second and third columns. With `a`, the group has only one score |
| `penalty` | Points subtracted for any other combination (only with `a`) |
| `brief` | Short name. Its questions add 1, 2, 3... |
| `style` | Layout of all its questions |
| `compact=yes` | Put its questions close together instead of filling the page |
| `together=yes` | If the group does not fit on the page, move all of it to the next one |
| `newpage=yes` | Start the group on a new page |
| `ordered=no` | Shuffle its questions too |
| `shownum=no` | The group has no number, and its questions are numbered as the others |

Inside, `\sub[...]{stem}{a}{b}{c}{d}` accepts the options of `\question`. `\vfillquestion[main=8]{2cm}`, after group 8, leaves
2 cm of blank space.

The old way of writing groups still works. Each question has its own number, and
`main` says which group it belongs to:

```latex
\mainquestion[a=2, b=1, penalty=0.5]{1001}{Title}{Introduction}
\question[main=1001, ordered=yes]{10}{stem}{a}{b}{c}{d}
\question[main=1001, ordered=yes]{11}{stem}{a}{b}{c}{d}
```

### Other LaTeX commands

| Command | Use |
|---|---|
| `\develquestion[score=, brief=]{number}{title}{text}` | Open question |
| `\wordingopn{part 1}{part 2}{part 3}` | Three parts inside an open question |
| `\wordingfig{before}{size}{file}{after}` | Picture in a stem |
| `\responsefig{size}{file}` | Picture as an answer |
| `\codebox{...}`, `\usecode{name}` | Code |
| `\addquestion{folder/file}` | Load a question or a group from its own file |
| `\emptypage{number}{text}` | Extra page, for calculations |

### Commands

| Command | What it does |
|---|---|
| `qrworkspace -c -d 261217` | Create a workspace. If it already exists, **it replaces your `main.tex`** with the sample |
| `qrgenerator -n 60` | Generate 60 copies. It deletes the previous ones |
| `qrgenerator -a -b 61 -n 10` | Add 10 copies, starting at 61 |
| `qrgenerator -n 60 -P 8` | Keep only the copies with exactly 8 pages |
| `qrscanner -p` | Read the scanned exams, from the beginning |
| `qrscanner -q` | Create the marks and the corrected PDFs |
| `qrscanner -C` | Copies of the PDFs with a password, in `results/encrypted`. The passwords are in `results/xls/261217_password.csv` |
| `qrscanner -S 5` | Only for practising: pretend that 5 students have answered. **It empties `scanned`** |
| `qrgrader` | Open the window |
| `qrgrader -s open1` | Open it with a rubric. With `-r`, in random order; with `-l`, locked |
| `qrsheets -w "Name" -u file` | Upload a file to Google Sheets |

`qrgenerator` and `qrscanner` use 4 processor cores. With `-j 8` they use 8 and go faster.
If you cannot scan at 400 dpi, tell `qrscanner -p` the resolution with `-d 300`.

To share a workspace with other teachers through Google Drive, see
[qrworkspace.md](qrworkspace.md).

### Files

Instead of `261217`, yours have the date of your exam.

| File | What it has |
|---|---|
| `source/main.tex` | Your exam |
| `generated/` | The copies to print |
| `scanned/` | The scanned pages |
| `results/pdf/` | The exam of each student |
| `results/xls/261217_table.csv` | The marks |
| `results/xls/261217_questions.csv` | The points of each question |
| `results/xls/261217_data.csv` | The list of students. You create it |
| `results/xls/261217_nia.csv` | The student ID of each copy |
| `results/xls/261217_raw.csv` | The answers as zeros and ones, for other programs |
| `data/261217_generated.csv` | What was printed and where. **Without it, the exam cannot be graded** |
| `data/261217_detected.csv` | What was crossed out, with your corrections |
| `config/config.yaml` | The workbook and the rotated pages |
| `open1.scm`, `open1.yaml` | A rubric and the points you have given with it |

### The columns of `questions.csv`

| ID | TYPE | A | B | C | D | BRIEF | MAIN |
|---|---|---|---|---|---|---|---|
| 7 | Q | 0.5 | −0.125 | −0.125 | −0.125 | sum | 7 |
| 99 | Q | 0.5 | −0.125 | −0.125 | −0.125 | code1 | 8 |
| 9 | M | 2 | 1 | −0.5 | −0.5 | fall | 9 |
| 98 | G | 0 | 0 | 0 | 0 | fall1 | 9 |
| 12 | O | 1.5 | 0 | 0 | 0 | open1 | 12 |

`ID` is the number of the question, and A, B, C and D the points of each answer. `TYPE` is
`Q` for a closed question, `O` for an open one, `M` for a group with one score and `G` for
the questions of that group, which have no points of their own. `MAIN` is the number of the
group: here, 99 is the first question of group 8.
