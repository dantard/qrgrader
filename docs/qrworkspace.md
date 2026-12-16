# `qrworkspace` manual

`qrworkspace` does two jobs:

1. It **creates** a local qrgrader workspace (`qrgrading-YYMMDD/`).
2. It **syncs** a workspace with a Google Drive folder, so several graders can
   work on the same exam: clone, upload, push, pull, commit.

```
qrworkspace [-c [-d YYMMDD]]
            [--upload | --clone | --push | --pull | --commit FILE [FILE ...]]
            [-i FOLDER_ID] [--minimal] [--force] [--dry] [-s]
```

---

## 1. Options

| Option | Meaning |
|---|---|
| `-c`, `--create` | Create a new local workspace in the current directory. |
| `-d YYMMDD`, `--date YYMMDD` | Workspace date: a real date as 6 digits (`251399` is refused). **Only allowed together with `-c`.** If you leave it out, today's date is used. |
| `--upload` | Create the workspace on Drive by uploading the whole local tree. |
| `--clone` | Download a workspace from Drive into the current directory. Needs `-i`. |
| `--push` | Upload local changes to Drive. |
| `--pull` | Download remote changes from Drive. |
| `--commit FILE...` | Upload only the listed files. Paths are relative to the workspace root. |
| `--show-dir` | Print the Drive folder tree, with the ID of every folder and file (see [§6](#show-the-drive-folder-tree)). |
| `--links` | Write the name, name without extension and download link of every file in a Drive folder to `results/xls/YYMMDD_links.csv` (see [§6](#list-the-links-of-a-drive-folder)). |
| `-i ID`, `--folder-id ID` | Google Drive folder ID. What it points to depends on the command (see [§5](#5-what--i-means-for-each-command)). |
| `--minimal` | Leave out the heavy folders `generated/`, `scanned/`, `source/`, `encrypted/` and files whose names contain `~`. |
| `--force` | Use superuser rights (only works for the account set in `su`). |
| `--dry` | Dry run: report what would be transferred without doing it. |
| `-s`, `--silent` | Print only the summary, not every file. |

Only one sync action runs per call. If you pass more than one, the first in
this order wins: `--upload`, `--push`, `--pull`, `--commit`, `--links`, `--show-dir`. `--clone` and
`-c` are handled before all of them and then exit.

---

## 2. Creating a workspace

```bash
$ qrworkspace -c              # uses today's date, e.g. qrgrading-261126
$ qrworkspace -c -d 250312    # qrgrading-250312
Workspace qrgrading-250312 created successfully.
```

This creates:

```
qrgrading-250312/
├── config/
│   └── config.yaml        # workbook: none, folder_id: none, su: "*", owners: {}
├── data/
├── generated/
├── scanned/
├── results/
│   ├── xls/
│   └── pdf/
└── source/
    ├── main.tex           # sample exam
    └── qrgrader.sty       # LaTeX style
```

Notes:

- `-d` on its own (without `-c`) is an error.
- Running `-c` again on a workspace that already exists **overwrites
  `source/main.tex`, `source/qrgrader.sty` and `config/config.yaml`** with the
  defaults.
- The default config sets `su: "*"`, which turns off all permission checks.
  Set a real address before you share the workspace (see [§4](#4-configuration-configconfigyaml)).

All other commands (except `--clone`) must be run **from inside** the
workspace directory. The directory name must be exactly `qrgrading-` followed
by 6 digits, or the command stops with
`ERROR: qrsync must be run from a workspace directory`.

---

## 3. Google Drive access

### First run

The first sync command in a workspace:

1. Asks for the **QRGrader secret password**. It decrypts the bundled OAuth
   client and saves it as `config/client_secret.json`. If you don't have the
   password, ask the qrgrader maintainer.
2. Opens a browser for Google sign-in. The resulting token is saved as
   `config/credentials.json` and reused on later runs. When it expires, the
   browser opens again.

Both files are personal. So is `config/token.json`, which the GUI's Google
Sheets upload creates. None of the three is **ever uploaded**: `--upload`,
`--push` and `--commit` always skip them.

### Who you are

Every sync prints or uses the signed-in Google account. Its e-mail decides
your permissions.

### How a file is synced

Each file is compared with its counterpart by MD5 and modification time:

| Situation | `--push` / `--commit` / `--upload` | `--pull` / `--clone` |
|---|---|---|
| Same content (MD5 equal) | up to date; local mtime is set to the remote one | same |
| File exists only on the source side | uploaded (new) | downloaded (new) |
| Source side is newer | uploaded (replaces remote) | downloaded (replaces local) |
| Destination side is newer | **conflict**, nothing is changed | **conflict**, nothing is changed |

Things to know:

- A newer file is **never overwritten**: it is reported as a conflict. To
  settle one, delete or rename the file you want to lose, or touch the file
  you want to keep, and sync again.
- **Deletions are not synced.** A file deleted on one side stays on the other.
- Files are matched by name inside each folder.

At the end you get a summary such as:

```
Uploaded 3 files, up-to-date 41 files, skipped 2 files.
There are conflicts:
 - 250312_table.csv
Done :)
```

---

## 4. Configuration: `config/config.yaml`

```yaml
workbook: "FI 2026-27 Calificaciones"   # Google Sheets title, or "none"
folder_id: "1AbCd...xyz"                # Drive folder that mirrors this workspace
su: "teacher@example.com"               # superuser e-mail, or "*"
owners:                                 # per-user permissions
  teacher@example.com:
    - "*"
  grader1@example.com:
    - results/xls/250312_table.csv
    - results/xls/250312_questions.csv
```

| Key | Meaning |
|---|---|
| `workbook` | **Title** (not ID or URL) of the Google Sheets workbook that the rubric GUI uploads result CSVs into. Each CSV becomes a worksheet named after the file. `none` turns uploads off. |
| `folder_id` | ID of the Drive folder that mirrors this workspace. Filled in by `--upload`. Used by `--push`, `--pull`, `--commit`. It is the last part of `https://drive.google.com/drive/folders/<ID>`. |
| `su` | A single superuser e-mail. That account gets full rights **only when it also passes `--force`**. The value `"*"` makes everyone a superuser, with or without `--force`. |
| `owners` | Map of e-mail to a list of entries (see below). |

`owners` entries:

- `"*"`: full rights. The user may `--upload`, and `--push` / `--pull` everything.
- A file path relative to the workspace root, such as `results/xls/250312_raw.csv`:
  - with `--push`, the user uploads **only** these files. The match is exact,
    so directory paths don't work.
  - with `--pull`, these files are **not** downloaded, so the user's own
    copies are not overwritten by someone else's.

> When a command changes `folder_id` (`--upload`, or `-i` with `--push`,
> `--pull`, `--commit`), `config.yaml` is written back with `yaml.dump()`,
> so comments and key order are lost. Dry runs never write it. Keep a commented reference copy
> elsewhere (the repository has `config.example.yaml`).

### Permission summary

"Full" means: `su` matches and `--force` is given, **or** `su` is `"*"`,
**or** the user has `"*"` in `owners`.

| Command | Full rights | Listed in `owners` with files | Not listed |
|---|---|---|---|
| `--upload` | yes | denied | denied |
| `--push` | everything | only their files | denied |
| `--pull` | everything | everything except their files | everything |
| `--commit` | any file | only their files | denied |
| `--clone` | yes | yes | yes (not checked) |

Drive's own sharing settings still apply: a user can only read or write
folders that are shared with their Google account.

---

## 5. What `-i` means for each command

| Command | `-i` is... |
|---|---|
| `--upload` | the **parent** folder (My Drive root if omitted). A folder named after the workspace (`qrgrading-YYMMDD`) is created in it, or reused if it already exists. Its ID is saved as `folder_id`. |
| `--clone` | the **workspace folder** itself. Required. |
| `--push`, `--pull`, `--commit` | the **workspace folder** itself. Optional: overrides `folder_id` from the config. |
| `--links`, `--show-dir` | **any** folder whose files you want listed. Optional: defaults to `folder_id`. |

Any `-i` you pass is also **saved** as `folder_id` in `config.yaml`
(for `--upload` it is then replaced by the new folder's ID). The exceptions
are `--links` and `--show-dir`, which never change the config.

---

## 6. Typical workflows

### Teacher: publish a new exam

```bash
qrworkspace -c -d 250312
cd qrgrading-250312
# edit config/config.yaml: set su, owners, workbook
# ... prepare, generate, scan ...
qrworkspace --upload -i <PARENT_FOLDER_ID> --force
```

Then share the Drive folder with the graders.

### Grader: get a copy

From the directory where the workspace should go (**not** inside another
workspace):

```bash
qrworkspace --clone -i <WORKSPACE_FOLDER_ID>            # everything
qrworkspace --clone -i <WORKSPACE_FOLDER_ID> --minimal  # without PDFs/scans/sources
cd qrgrading-250312
```

The folder is downloaded into `./<Drive folder name>/`. The credentials
created during the clone are moved into the new workspace's `config/`.

> `--clone` refuses to run inside a workspace. It uses a temporary
> `./config/` folder in the current directory and **deletes it** at the end,
> so don't run it from a directory that has a `config/` folder you want to
> keep.

### Daily sync

```bash
qrworkspace --pull                     # get others' changes
# ... grade ...
qrworkspace --push                     # send yours (filtered by owners)
qrworkspace --commit results/xls/250312_table.csv   # or just one file
```

Check first with `--dry`:

```bash
qrworkspace --push --dry
```

### List the links of a Drive folder

```bash
qrworkspace --links -i <FOLDER_ID>
Saved 87 links to .../results/xls/250312_links.csv
```

Each line of the file is `name<TAB>stem<TAB>link`, sorted by name, with one
line per file directly inside the folder. `stem` is the name without its
extension (`250312_0001.pdf` gives `250312_0001`). The link is the file's **direct download**
address (`webContentLink`, `https://drive.google.com/uc?id=...&export=download`):
opening it downloads the file instead of showing it in the Drive viewer.
Subfolders and native Google Docs/Sheets/Slides have no download link, so
they are left out. The link works for anyone only if the file or folder is
shared as "Anyone with the link": `--links` does not change sharing. The
file is overwritten on each run.

Example: after uploading the corrected exams, run it on the Drive folder
that holds `results/pdf/` to get a name-to-link table you can send to
students.

### Show the Drive folder tree

```bash
$ qrworkspace --show-dir                 # the workspace folder (folder_id)
$ qrworkspace --show-dir -i <FOLDER_ID>  # any folder
./  [1AbC...]
├── config/  [1Def...]
│   └── config.yaml  [1Ghi...]
└── results/  [1Jkl...]
    ├── pdf/  [1Mno...]
    │   ├── 250312_0001.pdf  [1Pqr...]
    │   └── 250312_0002.pdf  [1Stu...]
    └── xls/  [1Vwx...]
        └── 250312_table.csv  [1Yza...]
```

Folders end with `/`. Every entry shows its Drive ID in brackets, so you
can copy it into `-i` (for example, the `pdf/` folder ID for `--links`).
The whole tree is walked, one Drive request per folder, so large trees take
a while.

### Teacher: override as superuser

```bash
qrworkspace --push --force
qrworkspace --pull --force
```

---

## 7. Caveats

- **`--minimal`** skips the folders `generated/`, `scanned/`, `source/` and
  `encrypted/` with `--clone`, `--upload`, `--push` and `--pull`. On download
  the folder match is a substring match, so any path containing one of those
  words is skipped. It has no effect on a `--push` by a user with files in
  `owners`, because that push already uploads only their own files.
- **`--dry`** works with every sync command, including `--clone`. It
  transfers nothing, creates no folders, and does not change `config.yaml`.
- Paths in `owners` and `--commit` may use `/` on any OS, including Windows.
- The account in `su` without `--force` gets only what `owners` gives it.
