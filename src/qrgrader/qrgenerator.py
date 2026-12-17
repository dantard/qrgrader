#!/usr/bin/env python

from __future__ import print_function

import argparse
import os.path
import re
import sys
import time  # Added by Claude: for the wait in the generation loop
from multiprocessing import Manager
from os import listdir

import yaml

from qrgrader.common import get_workspace_paths, get_temp_paths, check_workspace, get_date, get_prefix
from qrgrader.generator import Generator
from qrgrader.utils import makedir


def has_buttons(rubric):
    """True if the user has already prepared this rubric (.scm file)"""
    if not os.path.exists(rubric):
        return False
    with open(rubric, "r", encoding='utf-8') as f:
        return bool((yaml.safe_load(f) or {}).get("buttons"))


def main():
    parser = argparse.ArgumentParser(description='Patching and detection')
    parser.add_argument('-b', '--begin', help='First exam number', default=1, type=int)
    parser.add_argument('-c', '--cleanup', help='Clear pool files', action='store_true')
    parser.add_argument('-f', '--filename', help='Specify .tex filename', default=None)
    parser.add_argument('-j', '--threads', help='Maximum number of threads to use (4)', default=4, type=int)
    parser.add_argument('-n', '--number', help='Number or exams to be generated', default=0, type=int)
    parser.add_argument('-P', '--pages', help='Acceptable number of pages of output PDF', default=-1, type=int)
    parser.add_argument('-T', '--temp', help='Specify temp directory', type=str, default="/tmp")
    parser.add_argument('-q', '--questions', help='Generate questions csv', action='store_true')
    parser.add_argument('-g', '--generated', help='Generate questions csv', action='store_true')
    parser.add_argument('-v', '--verbose', help='Extra verbosity', action='store_true')
    parser.add_argument('-a', '--append', help='Generate additional exams', action='store_true')
    args = vars(parser.parse_args())

    if not check_workspace():
        print("ERROR: qrscanner must be run from a workspace directory")
        sys.exit(1)

    date = get_date()
    prefix = get_prefix()

    (file, number, begin,
     threads, verbose, desired_pages,
     create_generated, create_questions, cleanup, temporary, filename) = (args["filename"], args["number"],
                                                                          args["begin"], args["threads"],
                                                                          args["verbose"], args["pages"],
                                                                          args["generated"], args["questions"],
                                                                          args["cleanup"], args["temp"], args["filename"])
    if number > 0:
        create_generated = True
        create_questions = True

    dir_workspace, dir_data, _, dir_generated, dir_xls, _, dir_source = get_workspace_paths(os.getcwd())
    _, dir_temp_generator = get_temp_paths(date, os.getcwd() if temporary is None else temporary)

    print("Workspace: {}".format(dir_temp_generator))

    if desired_pages != -1:
        print("WARNING: With -P option qrgenerator will generate a maximum of {} exams to get {} with {} pages".format(4 * number, number, desired_pages))
        # Removed by Claude: warning "may generate up to -j more exams than needed" (no longer true)

    if number > 0:
        # Changed by Claude: the folders are cleared after checking the source file (a
        # wrong -f emptied generated/), and the check uses the folder of the file (it
        # looked for the name alone in the current folder, so -f always failed)
        if filename is None:
            source = dir_source
            filename = dir_source + "main.tex"
        else:
            source = os.path.dirname(os.path.abspath(filename))
            filename = os.path.basename(filename)

        if not os.path.exists(os.path.join(source, filename)):
            print("ERROR: Source file {} does not exist".format(source + os.sep + filename))
            sys.exit(1)

        clear = not args.get("append")
        makedir(dir_generated, clear=clear)
        makedir(dir_temp_generator, clear=clear)

        print("** Starting parallelized generation (using {} threads)".format(threads))

        end = begin + (number if desired_pages == -1 else 4 * number)

        processes = []

        with Manager() as manager:
            queue = manager.BoundedSemaphore(threads)

            i = begin

            while i < end and len(os.listdir(dir_generated)) < number + begin - 1:
                queue.acquire()

                procs = [p for p in processes if not p.is_alive()].copy()
                for process in procs:
                    process.join()
                    processes.remove(process)

                # Added by Claude: count also the exams still being generated, so that -P
                # does not make more than needed; if one is discarded, another one is started
                if len(os.listdir(dir_generated)) + len(processes) >= number + begin - 1:
                    queue.release(); time.sleep(0.5); continue

                print("Creating exam {}{:03d} ({:d} ready)".format(date, i, len(os.listdir(dir_generated))))
                p = Generator(queue, filename, "{}{:03d}".format(date, i),
                              dir_temp_generator=dir_temp_generator,
                              dir_generated=dir_generated,
                              dir_source=source,
                              desired_pages=desired_pages,
                              verbose=verbose)

                processes.append(p)
                p.start()
                i += 1

            for p in processes:
                p.join()
            processes.clear()

            print("Done ({:d} exams generated).".format(len(os.listdir(dir_generated))))

        # Added by Claude: if no exam was generated, stop here: generated.csv and
        # questions.csv were emptied and it ended with "All Done"
        created = ["{}{:03d}.pdf".format(date, j) for j in range(begin, i)]
        if not any(os.path.exists(dir_generated + x) for x in created):
            print("ERROR: no exam could be generated (see the messages above). "
                  "generated.csv and questions.csv have not been changed")
            sys.exit(1)

    if create_generated:
        print("Creating generated.csv file")
        logs = sorted([x for x in listdir(dir_temp_generator) if x.endswith(".aux")])

        generated_filename = dir_data + prefix + "generated.csv"

        # The temporary files of the copies generated before may not exist anymore
        # (they are lost when the computer is restarted): keep the data of those copies
        # unless all of them have been generated again
        previous = []
        if (args["append"] or number == 0) and os.path.exists(generated_filename):
            exams = [os.path.splitext(x)[0] for x in logs]
            with open(generated_filename, "r", encoding='utf-8') as f:
                # The exam is the first 9 figures of the code, after its letter if it has one
                previous = [line for line in f if line.lstrip("MNOPQ")[:9] not in exams]

        w = open(generated_filename, "w", encoding='utf-8')
        w.writelines(previous)
        for f in logs:
            pdf_page = 0
            f = open(dir_temp_generator + os.sep + f, "r", encoding='utf-8')

            for line in f:
                if line.startswith("\\zref@newlabel{QRPOSE"):
                    words_with_numbers = re.findall(r'\b\w*\d\w*\b', line)
                    if len(words_with_numbers) != 5:
                        print("ERROR: QRPOSE line does not have 5 values: {}".format(line))
                        sys.exit(0)
                    else:
                        qr_data, posx, posy, abs_page, page_value = words_with_numbers

                        if qr_data.startswith("P"):
                            pdf_page += 1

                        line = "{},{},{},{},{},{},{}\n".format(qr_data, posx, posy, 0, 0, abs_page, pdf_page)
                        w.write(line)
            f.close()
        w.close()

    if create_questions:
        # Changed by Claude: only the logs of exams that were generated (the log of a
        # failed exam could be chosen, giving an incomplete questions.csv)
        logs = [x for x in listdir(dir_temp_generator) if x.endswith(".log")
                and os.path.exists(dir_generated + x[:-4] + ".pdf")]

        if len(logs) > 0:
            print("Creating questions csv file")

            any_log_will_do = dir_temp_generator + os.sep + logs[0]

            with open(any_log_will_do, "r", encoding='utf-8') as file:
                log = file.read()
                log = log.split(";;;")
                questions_number = []
                with open(dir_xls + prefix + "questions.csv".format(date), "w", encoding='utf-8') as filew:
                    data = "ID\tTYPE\tA\tB\tC\tD\tBRIEF\tMAIN\n"

                    for i in range(1, len(log) - 1):
                        line = log[i].replace("\n", "").replace("\t", "")
                        fields = line.split(";;")
                        fields = [f for f in fields if f != ""]
                        qtype = fields[1].strip() if len(fields) > 1 else ""

                        # Number of fields of each type (see the typeouts in qrgrader.sty)
                        if len(fields) in {"Q": (6, 7), "O": (6,), "M": (7,), "G": (4,)}.get(qtype, ()):

                            if fields[0] in questions_number:
                                print("\n****************************************************")
                                print("*** WARNING: Multiple questions with same id: {:2s} ***".format(fields[0]))
                                print("****************************************************")
                            else:
                                questions_number.append(fields[0])

                            if qtype == "M":  # group graded as a whole
                                line = "\t".join(fields + [fields[0]])
                            elif qtype == "G":  # question of one of those groups
                                line = "\t".join([fields[0], "G", "0", "0", "0", "0", fields[3], fields[2]])
                            else:
                                line = fields[0] + "\t" + fields[1] + \
                                       "\t" + (fields[3] if fields[2] == "a" else fields[4].replace(" ", "")) + \
                                       "\t" + (fields[3] if fields[2] == "b" else fields[4].replace(" ", "")) + \
                                       "\t" + (fields[3] if fields[2] == "c" else fields[4].replace(" ", "")) + \
                                       "\t" + (fields[3] if fields[2] == "d" else fields[4].replace(" ", "")) + \
                                       "\t" + fields[5] + "\t" + (fields[6] if len(fields) == 7 else fields[0])

                            data += line + "\n"

                            # Create .scm file for each O type question
                            if fields[1].strip() == "O":
                                rubric = dir_workspace + fields[5] + ".scm"
                                if has_buttons(rubric):
                                    print("Keeping the rubric of open question '{}'".format(fields[5]))
                                else:
                                    print("Creating .scm file for open question '{}'".format(fields[5]))
                                    with open(rubric, "w", encoding='utf-8') as file:
                                        file.write(f'config:\n  weight: {fields[3]}\n  page: 0\n  precision: 2\n')

                    filew.write(data)

    print("All Done :)")


if __name__ == "__main__":
    main()
