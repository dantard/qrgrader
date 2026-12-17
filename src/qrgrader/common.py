import os
import sys

import pandas
import yaml
from pandas import DataFrame

from qrgrader.code import Code
from qrgrader.code_set import CodeSet


def get_workspace_paths(base):
    dir_workspace = base + os.sep
    dir_data = dir_workspace + "data" + os.sep
    dir_scanned = dir_workspace + "scanned" + os.sep
    dir_generated = dir_workspace + "generated" + os.sep
    dir_xls = dir_workspace + "results" + os.sep + "xls" + os.sep
    dir_publish = dir_workspace + "results" + os.sep + "pdf" + os.sep
    dir_source = dir_workspace + "source" + os.sep
    return dir_workspace, dir_data, dir_scanned, dir_generated, dir_xls, dir_publish, dir_source

def get_workspace_paths_with_config(base):
    dir_workspace = base + os.sep
    dir_data = dir_workspace + "data" + os.sep
    dir_scanned = dir_workspace + "scanned" + os.sep
    dir_generated = dir_workspace + "generated" + os.sep
    dir_xls = dir_workspace + "results" + os.sep + "xls" + os.sep
    dir_publish = dir_workspace + "results" + os.sep + "pdf" + os.sep
    dir_source = dir_workspace + "source" + os.sep
    dir_config = dir_workspace + "config" + os.sep
    return dir_workspace, dir_data, dir_scanned, dir_generated, dir_xls, dir_publish, dir_source, dir_config

def get_workspace_path(name):
    dir_workspace, dir_data, dir_scanned, dir_generated, dir_xls, dir_publish, dir_source, dir_config = get_workspace_paths_with_config(os.getcwd())
    if name == "config":
        return dir_config
    elif name == "data":
        return dir_data
    elif name == "scanned":
        return dir_scanned
    elif name == "generated":
        return dir_generated
    elif name == "xls":
        return dir_xls
    elif name == "publish":
        return dir_publish
    elif name == "source":
        return dir_source
    else:
        raise Exception("Unknown workspace path name: {}".format(name))

def get_temp_paths(date, base):
    # Fixed by Claude: the folder depended only on the date, so two workspaces with
    # the same date shared it and mixed their pages (scanner) and exams (generator).
    # A short code made from the path of the workspace is added
    import hashlib
    date = date + "_" + hashlib.md5(os.getcwd().encode()).hexdigest()[:8]
    dir_scanner = base + os.sep + "__qrgrading__" + date + os.sep + "scanner" + os.sep
    dir_generator = base + os.sep + "__qrgrading__" + date + os.sep + "generator" + os.sep
    return dir_scanner, dir_generator


def get_date():
    if not check_workspace():
        raise Exception("get_date must be used from within a workspace directory")
    current_dir = os.path.basename(os.getcwd())
    date = current_dir.split("-")[1].strip("/")
    return date


def check_workspace():
    current_dir = os.getcwd()
    dir_name = os.path.basename(current_dir)
    name = dir_name.split("-")
    if len(name) != 2 or name[0] != "qrgrading" or len(name[1]) != 6 or not name[1].isdigit():
        return False
    return True


def get_prefix():
    date = get_date()
    return str(date) + "_"


class Rotations:
    """Angle (90, 180, 270) of the pages that the user has rotated in the GUI.
    They are the same for all the exams: 'rotations' ({page: angle}) in config/config.yaml"""

    def __init__(self, filename):
        self.filename = filename
        self.angles = {}

    def _read_config(self):
        if not os.path.exists(self.filename):
            return {}
        with open(self.filename, "r", encoding="utf-8") as f:
            return yaml.safe_load(f) or {}

    def load(self):
        self.angles = self._read_config().get("rotations") or {}

    def save(self):
        # Read it again in order to keep the rest of the configuration
        config = self._read_config()
        config.pop("rotations", None)
        if self.angles:
            config["rotations"] = self.angles
        os.makedirs(os.path.dirname(self.filename), exist_ok=True)
        with open(self.filename, "w", encoding="utf-8") as f:
            yaml.dump(config, f)

    def get(self, page):
        return self.angles.get(page, 0)

    def rotate(self, page, angle):
        angle = (self.get(page) + angle) % 360
        if angle == 0:
            self.angles.pop(page, None)
        else:
            self.angles[page] = angle


class Questions:
    def __init__(self, filename):
        self.filename = filename
        self.questions = None

    def load(self):
        if os.path.exists(self.filename):
            self.questions = pandas.read_csv(self.filename, sep='\t', header=0, index_col=0)
            return True
        return False

    def get_text(self, question):
        return self.questions.loc[question, "BRIEF"]

    def get_value(self, question, answer):
        return self.questions.loc[question, chr(answer + 64)]

    def get_type(self, question):
        return self.questions.loc[question, "TYPE"]

    def get_questions(self):
        return self.questions.index.tolist()

    # GROUPS GRADED AS A WHOLE
    # The group is a question of type M, without codes, that has the values.
    # Its questions (type G) have the codes and are worth nothing.

    def get_groups(self):
        return [q for q in self.get_questions() if self.get_type(q) == "M"]

    def get_group(self, question):
        return int(self.questions.loc[question, "MAIN"])

    def get_group_questions(self, group):
        return [q for q in self.get_questions() if self.get_type(q) == "G" and self.get_group(q) == group]

    # GROUPS WITH INDEPENDENT QUESTIONS
    # Its questions are of type Q and MAIN is the number of the group. Their own
    # number is only for the codes: for the user they are 8.1, 8.2...

    def get_number(self, question):
        """Number of the question, or that of its group, and position in the group"""
        if self.get_type(question) != "Q" or "MAIN" not in self.questions.columns:
            return question, 0
        group = self.get_group(question)
        if group == question:
            return question, 0
        members = [q for q in self.get_questions() if self.get_type(q) == "Q" and self.get_group(q) == group]
        return group, members.index(question) + 1

    def get_label(self, question):
        number, position = self.get_number(question)
        return f"{number}.{position}" if position else str(number)

    def get_columns(self):
        """Questions that have a column in the raw and table files: sorted by number,
        as the raw file is, and the open ones at the end"""
        closed = [q for q in self.get_questions() if self.get_type(q) in ("Q", "M")]
        opened = [q for q in self.get_questions() if self.get_type(q) == "O"]
        return sorted(closed, key=self.get_number) + sorted(opened)

    def get_group_answer(self, group, exam_codes):
        """Answer of the group in an exam: 1, 2 or 3 if that is the only one marked in
        all its questions, 4 for any other combination and None if it is incomplete"""
        marked = []
        for question in self.get_group_questions(group):
            codes = [exam_codes.first(question=question, answer=i) for i in (1, 2, 3, 4)]
            # As in the rest of the questions, a missing code is a marked one
            marked.append([i for i, code in enumerate(codes, 1) if code is None or code.marked])

        if not marked or not all(marked):
            return None
        if all(m == marked[0] for m in marked) and len(marked[0]) == 1:
            return marked[0][0]
        return 4

    def get_mark_value(self, code, exam_codes):
        """Value that tells if a marked code is right (> 0) or wrong"""
        if self.get_type(code.question) != "G":
            return self.get_value(code.question, code.answer)
        group = self.get_group(code.question)
        answer = self.get_group_answer(group, exam_codes)
        return 0 if answer is None else self.get_value(group, answer)


class Generated(CodeSet):

    # Changed by Claude: height = height of the page in mm (it was always 297, A4)
    def __init__(self, ppm, height=297):
        super().__init__()
        self.ppm = ppm
        self.height = height

    def load(self, filename):
        if not os.path.exists(filename):
            return False

        with open(filename, "rb") as f:
            for line in f.readlines():
                data, x, y, w, h, pag, pdf_pag = line.decode().strip().split(",")
                x = int(int(x) / 65535 * 0.351459804 * self.ppm)
                # Changed by Claude: self.height instead of 297. LaTeX measures y from the
                # bottom of the page and the images from the top
                y = int(self.height * self.ppm - int(int(y) / 65535 * 0.351459804 * self.ppm))
                self.append(Code(data, int(x), int(y), 120, 120, int(pag), int(pdf_pag)))
        return True


class StudentsData:
    def __init__(self, filename):
        self.filename = filename
        self.data = None

    def load(self):
        if os.path.exists(self.filename):
            self.data = pandas.read_csv(self.filename, sep='\t', header=0)
            return True
        return False

    def get_name(self, nia):
        if self.data is None:
            return None
        by_nia = self.data[self.data["NIA"] == nia]
        if by_nia.empty:
            return None

        return by_nia.iloc[0]["NAME"]

    def get_group(self, nia):
        if self.data is None:
            return None
        by_nia = self.data[self.data["NIA"] == nia]
        if by_nia.empty:
            return None

        return by_nia.iloc[0]["GROUP"]

    def get_nia_from_name(self, name):
        if self.data is None:
            return None
        # Fixed by Claude: the exact name first; otherwise "Pérez, Ana" could
        # return the NIA of "Pérez, Ana María", if that one was before in the list
        by_name = self.data[self.data["NAME"].str.lower() == str(name).lower()]
        if not by_name.empty:
            return by_name.iloc[0]["NIA"]
        by_name = self.data[self.data["NAME"].str.contains(name, case=False, regex=False)]
        if by_name.empty:
            return None

        return by_name.iloc[0]["NIA"]

    def get_all_nias(self):
        if self.data is None:
            return []
        return self.data["NIA"].tolist()

    def get_all_names(self):
        if self.data is None:
            return []
        return self.data["NAME"].tolist()

    def get_all_groups(self):
        if self.data is None:
            return []
        return self.data["GROUP"].tolist()


class Password:

    def __init__(self, filename):
        self.filename = filename
        self.password = None

    def load(self):
        if os.path.exists(self.filename):
            if os.path.exists(self.filename):
                self.password = pandas.read_csv(self.filename, sep='\t', header=0)
                return True
            return False

    def get_password(self, exam_id):
        if self.password is None:
            return None
        by_exam = self.password[self.password["EXAM ID"] == int(exam_id)]
        if by_exam.empty or by_exam.iloc[0]["PASSWORD"] is None:
            return None
        return by_exam.iloc[0]["PASSWORD"]


class Nia:

    def __init__(self, type_n):
        self.valid_nias = []
        self.codes = type_n
        self.all_nia = []
        self.nia = {}

    def load(self, type_n=None):
        if type_n is not None:
            self.codes = type_n
        exams = list(set(int(code.data[1:10]) for code in self.codes))
        for exam in exams:
            codes = sorted(
                code.data
                for code in self.codes.select(exam=exam % 1000)
                if code.marked
            )
            nia = int("".join([c[-1] for c in codes])) if len(codes) > 0 else 0
            self.nia[exam] = int(nia)
        return True

    def update_exam(self, exam_id):
        codes = sorted(
            code.data
            for code in self.codes.select(exam=exam_id % 1000)
            if code.marked
        )
        nia = int("".join([c[-1] for c in codes])) if len(codes) > 0 else 0
        self.nia[exam_id] = int(nia)

    def get_nia(self, exam):
        # EXAM FORMAT: 240509002
        nia = self.nia.get(exam, None)
        if nia is None:
            return "?", "No exam", None
        elif str(nia).isdigit():
            # Fixed by Claude: all_nia was never filled, so duplicated NIAs were not
            # detected. 0 (no NIA marked) is not taken as a duplicate
            self.all_nia = list(self.nia.values())
            if nia != 0 and self.all_nia.count(nia) > 1:
                return "D", str(nia), nia
            elif len(self.valid_nias) > 0 and nia not in self.valid_nias:
                return "?", str(nia), nia
            return "", str(nia), int(nia)
        return "#", str(nia), None

    def get_exam(self, nia):
        for k, v in self.nia.items():
            if v == nia:
                return k
        return None

    def set_nia(self, exam_id, nia):
        # EXAM FORMAT: 240509002
        self.nia[int(exam_id)] = int(nia)

    def set_valid_nias(self, nias):
        self.valid_nias = nias

    def save(self, filename):
        if self.nia is None:
            return False
        with open(filename, "w", encoding='utf-8') as f:
            f.write("EXAM ID\tNIA\n")
            for k, v in self.nia.items():
                f.write(str(k) + "\t" + str(v) + "\n")
        return True




def get_narrowest_type(cell):
    try:
        res = int(cell)
    except ValueError:
        try:
            res = float(cell)
        except ValueError:
            res = str(cell)

    return res
