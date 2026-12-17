import argparse
import os
import shutil
import sys
import time
from itertools import accumulate
from multiprocessing import Manager, Pool, Process
from random import randint

import qrgrader.utils as utils
import cv2
import pandas as pd
import pymupdf
from PyQt5.QtCore import QObject, pyqtSignal
from PyQt5.QtWidgets import QGraphicsRectItem
from pymupdf.mupdf import PDF_ENCRYPT_KEEP

from qrgrader.code import Code
from qrgrader.code_set import CodeSet, PageCodeSet
from qrgrader.common import check_workspace, get_workspace_paths, get_temp_paths, Generated, Questions, get_date, Nia, \
    StudentsData, Nia
from qrgrader.page_processor import PageProcessor
from qrgrader.utils import makedir
from datetime import timedelta


def main():
    parser = argparse.ArgumentParser(description='Patching and detection')

    parser.add_argument('-a', '--annotate', help='Annotate files', action="store_true")
    parser.add_argument('-B', '--begin', type=int, help='First page to process', default=0)
    parser.add_argument('-c', '--correct', help='Correct QRs position (according to -x -y and -z)', action="store_true")
    parser.add_argument('-C', '--encrypt', help='Encrypt PDF files', action="store_true")
    # Removed by Claude: -d/--dpi. The pages are always read at 400 dpi (PageProcessor
    # did not receive it), whatever the resolution of the scan, and several sizes
    # assume 400 dpi (120 and 500 pixels), so another value could only cause errors
    parser.add_argument('-e', '--reconstruct', help='Reconstruct exams', action="store_true")
    parser.add_argument('-E', '--end', type=int, help='Last page to process', default=None)
    parser.add_argument('-g', '--export', type=str, help='Export project for storage', default=None)
    parser.add_argument('-j', '--threads', help='Number of threads to be used for processing', type=int, default=4)
    parser.add_argument('-n', '--nia', help='Create NIA file', action="store_true")
    parser.add_argument('-p', '--process', help='Options -sne', action="store_true")
    parser.add_argument('-q', '--postprocess', help='Options -nrta', action="store_true")
    # Fixed by Claude: type=float (it was int, so -R 0.5 gave an error)
    parser.add_argument('-R', '--ratio', type=float, help='Resize image to save space', default=0.25)
    parser.add_argument('-r', '--raw', help='Create RAW file', action="store_true")
    parser.add_argument('-s', '--scan', help='Process pages in scanned folder', action="store_true")
    parser.add_argument('-S', '--simulate', help='Create random marked files', type=int, default=0)
    parser.add_argument('-t', '--table', help='Generate table',action="store_true")
    parser.add_argument('-T', '--temp', help='Specify temp directory', type=str, default="/tmp")
    parser.add_argument('-x', '--xdisp', help='Specify printer X displacement', type=float, default=0.0)
    parser.add_argument('-y', '--ydisp', help='Specify printer Y displacement', type=float, default=0.0)
    parser.add_argument('-z', '--zoom', help='Specify printer zoom', type=float, default=1.0)



    args = vars(parser.parse_args())

    if not check_workspace():
        print("ERROR: qrscanner must be run from a workspace directory")
        sys.exit(1)

    dir_workspace, dir_data, dir_scanned, dir_generated, dir_xls, dir_publish, dir_source = get_workspace_paths(os.getcwd())
    dir_temp_scanner, _ = get_temp_paths(get_date(), os.getcwd() if args.get("temp") is None else args.get("temp"))

    prefix = str(get_date()) + "_"
    ppm = 400 / 25.4  # Changed by Claude: it was args.get("dpi") (-d removed)
    ws_date = get_date()

    # Added by Claude: size of the pages, taken from a generated copy, so that any paper
    # size works (all the pages must have the same size). A4 if there are no copies
    page_width, page_height = 595.28, 842
    generated_pdfs = sorted(f for f in os.listdir(dir_generated) if f.endswith(".pdf")) if os.path.isdir(dir_generated) else []
    if generated_pdfs:
        with pymupdf.open(dir_generated + generated_pdfs[0]) as document:
            page_width, page_height = document[0].rect.width, document[0].rect.height
    page_height_mm = round(page_height * 25.4 / 72, 1)

    if args.get("export") is not None:
        path = args.get("export")
        if not os.path.exists(path):
            print("ERROR: Export path {} does not exist".format(path))
            sys.exit(1)

        base_dir = path + os.sep + "qrgrading-" + get_date()

        print("Exporting to {}".format(base_dir))

        makedir(base_dir, clear=True)
        makedir(base_dir + os.sep + "scanned", clear=True)
        makedir(base_dir + os.sep + "generated", clear=True)
        #shutil.copytree("generated", base_dir + os.sep + "generated")
        # Fixed by Claude: dirs_exist_ok=True, otherwise exporting again to the same
        # folder failed (FileExistsError) and left the export half done
        shutil.copytree("data", base_dir + os.sep + "data", dirs_exist_ok=True)
        shutil.copytree("results", base_dir + os.sep + "results", dirs_exist_ok=True)
        shutil.copytree("source", base_dir + os.sep + "source", dirs_exist_ok=True)

        for item in os.listdir("."):
            s = os.path.join(".", item)
            if os.path.isfile(s):
                shutil.copy2(s, base_dir)
        sys.exit(0)

    if args.get("process"):
        args["scan"] = True
        args["nia"] = True
        args["reconstruct"] = True

    if args.get("postprocess"):
        args["nia"] = True
        args["raw"] = True
        args["table"] = True
        args["annotate"] = True

    zoom = args.get("zoom", 1.0)
    xdisp = args.get("xdisp", 0.0)
    ydisp = args.get("ydisp", 0.0)

    if args.get("correct") > 0:
        codes = CodeSet()
        if not codes.load(dir_data + prefix + "detected.csv"):
            print(f"ERROR: file {os.path.basename(dir_data + prefix + 'detected.csv')} not found")
            sys.exit(1)

        for code in codes:
            code: Code
            code.x = code.x * zoom + xdisp
            code.y = code.y * zoom + ydisp
            code.w = code.w * zoom
            code.h = code.h * zoom

        codes.save(dir_data + prefix + "detected.csv")


    if (simulate := args.get("simulate")) > 0:
        print("Simulation in progress ({} files)".format(simulate))
        makedir(dir_scanned, clear=True)

        generated = Generated(72 / 25.4, page_height_mm)  # Changed by Claude: page_height_mm

        if not generated.load(dir_data + prefix + "generated.csv"):
            print(f"ERROR: file {os.path.basename(dir_data + prefix + 'generated.csv')} not found")
            sys.exit(1)

        pdf_filenames = [f for f in os.listdir(dir_generated) if f.endswith(".pdf")]
        pdf_filenames.sort()

        for pdf_filename in pdf_filenames[0:simulate]:
            print("Marking random answers in {}".format(pdf_filename), end="\r")

            new_pdf = pymupdf.open()
            doc = pymupdf.open(dir_generated + pdf_filename)

            exam = pdf_filename[6:9]

            for page in doc:

                filtered = generated.select(type=Code.TYPE_A, exam=int(exam), page=page.number + 1)
                for question in filtered.get_questions():
                    qrs = filtered.select(type=Code.TYPE_A, question=question)
                    for qr in qrs:
                        if qr.answer == randint(1, 4):
                            x = qr.x + 5
                            y = qr.y - 7
                            w = 10
                            h = 10
                            annot = page.add_redact_annot(pymupdf.Rect(x, y, x + w, y + h), fill=(0.5, 0.5, 0.5), cross_out=False)
                            break

                nias = generated.select(type=Code.TYPE_N, exam=int(exam), page=page.number + 1)
                if len(nias) > 0:
                    figures = max([nia.number//10 for nia in nias])
                    for i in range(figures + 1):
                        r = randint(0, 9)
                        qr = nias.first(number=i * 10 + r)
                        if qr is not None:
                            x = qr.x + 5
                            y = qr.y - 7
                            w = 10
                            h = 10
                            annot = page.add_redact_annot(pymupdf.Rect(x, y, x + w, y + h), fill=(0.5, 0.5, 0.5), cross_out=False)

                # Apply the redactions
                page.apply_redactions()
                # Get the images with the marked codes
                # Changed by Claude: 400 dpi, it was args.get("dpi") (-d removed)
                pix = page.get_pixmap(matrix=pymupdf.Matrix(400 / 72, 400 / 72))
                # Insert the new page and the image inside it
                new_page = new_pdf.new_page(width=page.rect.width, height=page.rect.height)  # Changed by Claude: it was A4
                new_page.insert_image(new_page.rect, stream=pix.tobytes("jpg"), width=pix.width, height=pix.height)
                # To be sure avoiding memory leaks
                del pix

            new_pdf.save(dir_scanned + pdf_filename)
            new_pdf.close()
            doc.close()

        print("\nSimulation done.")

    if args.get("scan", False):
        # Fixed by Claude: the images of a previous scan were kept and could be put
        # in the exams by -e. All the scanned files are processed again, so they go
        makedir(dir_temp_scanner, clear=True)

        first_page = args.get("begin")
        last_page = args.get("end")

        generated = Generated(ppm, page_height_mm)  # Changed by Claude: page_height_mm
        if not generated.load(dir_data + prefix + "generated.csv"):
            print(f"ERROR: file {os.path.basename(dir_data + prefix + 'generated.csv')} not found")
            sys.exit(1)

        files = []
        for i, filename in enumerate(sorted([x for x in os.listdir(dir_scanned) if x.endswith(".pdf")])):
            document = pymupdf.open(dir_scanned + filename)
            files.append((i, filename, first_page, len(document) if last_page is None else last_page))
            document.close()

        total_length = sum(length-first for _, _, first, length in files)
        if total_length <= 0:
            print("No pages to process. Exiting.")
            sys.exit(0)
        time_begin = time.time()
        time_remaining = 0
        elapsed = 0

        with Manager() as manager:

            done = 0
            processes = []
            detected = manager.list()
            semaphore = manager.BoundedSemaphore(args.get("threads"))

            for index, filename, first, length in files:

                index > 0 and print() # for the \r at the end of the last line
                print(f">> Processing file {filename} ({index+1}/{len(files)})")

                for i in range(first, length):

                    semaphore.acquire()
                    done += 1

                    procs = [p for p in processes if not p.is_alive()].copy()
                    for process in procs:
                        process.join()
                        processes.remove(process)

                    # We send the filename and open the document in the process for three reasons:
                    # 1. Sending the page object is not possible because it is not pickable
                    # 2. Rendering the page image in parallel make the whole process much faster
                    # 3. For some reason sending the image to the process creates memory overflow

                    process = PageProcessor(semaphore, dir_scanned + filename, i, generated, detected, dir_images=dir_temp_scanner, resize=args.get("ratio"))
                    processes.append(process)
                    process.start()

                    #while len([p for p in processes if p.is_alive()]) >= 4:
                    #    time.sleep(0.25)

                    time_remaining = (time.time() - time_begin) / (done+1) * (total_length - done)
                    h, r = divmod(int(time_remaining), 3600)
                    m, s = divmod(r, 60)

                    print(f"   Processed {done}/{total_length} ({100*done/total_length:.1f}%) ({len(detected)} codes found) remaining: {h:02}:{m:02}:{s:02}", end="\r")

            print() # for the \r at the end of the last line

            for process in processes:
                process.join()

            codes = CodeSet()
            codes.extend(detected)
            codes.save(dir_data + prefix + "detected.csv")

    if args.get("reconstruct") or args.get("nia") or args.get("raw") \
            or args.get("annotate") or args.get("encrypt") or args.get("table"):
        codes = CodeSet()
        if not codes.load(dir_data + prefix + "detected.csv"):
            print(f"ERROR: file {os.path.basename(dir_data + prefix + 'detected.csv')} not found")
            sys.exit(1)

        exams = codes.get_exams()
        date = codes.get_date()

    if args.get("reconstruct"):
        print(">> Reconstructing exams")
        images = os.listdir(dir_temp_scanner)
        for exam in exams:
            filename = dir_publish + "{}{:03d}.pdf".format(date, exam)
            pdf_file = pymupdf.open()
            exam_images = sorted([x for x in images if x.startswith("page-{}-{}-".format(date, exam))])
            for image in exam_images:
                # Changed by Claude: size of the pages of the exam, it was always A4 (595.28 x 842)
                page = pdf_file.new_page(width=page_width, height=page_height)  # noqa
                page.insert_image(pymupdf.Rect(0, 0, page_width, page_height), filename=dir_temp_scanner + os.sep + image)

            pdf_file.save(filename)


    if args.get("nia"):
        nia_filename = dir_xls + prefix + "nia.csv"
        print(f">> Creating {os.path.basename(nia_filename)} file")
        nia = Nia(codes.select(type=Code.TYPE_N))
        nia.load()
        nia.save(nia_filename)

        # with open(nia_filename, "w", encoding='utf-8') as f:
        #    f.write("EXAM\tNIA\n")
        #    for exam in exams:
        #        nia = {0: 'Y', 1: 'Y', 2: 'Y', 3: 'Y', 4: 'Y', 5: 'Y'}
        #        exam_codes = type_n.select(exam=exam)
        #        for row in range(6):
        #            for number in range(10):
        #                result = exam_codes.first(number=row * 10 + number)
        #                if result is None or result.marked:
        #                    nia[row] = number if nia[row] == 'Y' else 'X'
        #        nia = "".join([str(x) for x in nia.values()])
        #
        #        f.write("{}\t{}\n".format(date * 1000 + exam, nia))

    if args.get("raw"):
        raw_filename = dir_xls + prefix + "raw.csv"
        print(f">> Creating {os.path.basename(raw_filename)} file")
        with open(raw_filename, "w", encoding='utf-8') as f:
            # # Header
            # line = "DATE\tEXAM"
            # for qn in codes.get_questions():
            #     for an in codes.get_answers():
            #         line += "\tQ{:d}{}".format(qn, chr(64 + an))
            # for on in codes.get_open():
            #     line += "\tO{:d}".format(on)
            # f.write(line + "\n")

            # Exams
            type_a = codes.select(type=Code.TYPE_A)
            type_o = codes.select(type=Code.TYPE_O)
            questions = type_a.get_questions()
            answers = type_a.get_answers()
            openq = type_o.get_open()

            # print("questions: {}".format(questions))
            # print("answers: {}".format(answers))
            # print("openq: {}".format(openq))

            # The same columns as in the table. Groups graded as a whole have
            # their own columns instead of those of their questions
            xls_questions = Questions(dir_xls + prefix + "questions.csv")
            groups = []
            if xls_questions.load():
                groups = xls_questions.get_groups()
                questions = [q for q in xls_questions.get_columns() if xls_questions.get_type(q) != "O"]

            for exam in exams:
                exam_codes = type_a.select(exam=exam)
                line = f"{date}\t{exam}"
                for question in questions:
                    if question in groups:
                        group_answer = xls_questions.get_group_answer(question, exam_codes)
                        line += "".join("\t1" if answer == group_answer else "\t0" for answer in answers)
                        continue

                    for answer in answers:
                        result = exam_codes.first(question=question, answer=answer)
                        line += "\t1" if result is None or result.marked else "\t0"

                for _ in openq:
                    line += "\t0"
                f.write(line + "\n")
    if args.get("table"):
        table_filename = dir_xls + prefix + "table.csv"
        print(f">> Creating {os.path.basename(table_filename)} file")
        type_n = codes.select(type=Code.TYPE_N)
        # print(type_n)
        # nia = Nia(dir_xls + prefix + "nia.csv")
        # nia.load()
        nia = Nia(type_n)
        nia.load()

        students_data = StudentsData(dir_xls + os.sep + str(ws_date) + "_data.csv")
        students_data.load()

        questions = Questions(dir_xls + os.sep + str(ws_date) + "_questions.csv")
        questions.load()

        raw = pd.read_csv(dir_xls + os.sep + str(ws_date) + "_raw.csv", sep='\t', header=None)
        raw.iloc[:, 0] = raw.iloc[:, 0] * 1000 + raw.iloc[:, 1]
        raw.set_index(raw.iloc[:, 0], inplace=True)
        raw = raw.astype(str) # to avoid problems with the formulas when the index is numeric


        hdr = 4  # Number of header rows

        # Fill the header
        percent_answ = '=SUM(OFFSET(INDIRECT("RC", FALSE), 1, 0, ROWS(A:A)-ROW(), 1))/COUNT(OFFSET(INDIRECT("RC", FALSE), 1, 0, ROWS(A:A)-ROW(), 1))'
        percent_ques = f'=SUM(OFFSET(INDIRECT("RC", FALSE), {hdr}, -3, ROWS(A:A) - ROW()-4, 4))/COUNT(OFFSET(INDIRECT("RC", FALSE), {hdr}, 0, ROWS(A:A)-ROW(), 1))'
        names, qn, ans_letter, ans_value, ans_perc = [], [], [], [], []

        num_open = 0
        for question in questions.get_columns():
            if questions.get_type(question) in ("Q", "M"):
                names.extend([questions.get_text(question), "", "", percent_ques])
                qn.extend([questions.get_label(question)] * 4)
                ans_value.extend([questions.get_value(question, i + 1) for i in range(4)])
                ans_letter.extend([chr(65 + i) for i in range(4)])
                ans_perc.extend([percent_answ] * 4)
            else:
                names.append(questions.get_text(question))
                qn.append(question)
                ans_letter.append("O")
                ans_value.append(questions.get_value(question, 1))
                #ans_perc.append('=countif((INDIRECT(ADDRESS(6, COLUMN()) & ":" & ADDRESS(ROWS(6:1000), COLUMN()))),">0")/count((INDIRECT(ADDRESS(6, COLUMN()) & ":" & ADDRESS(ROWS(6:1000), COLUMN()))))')
                ans_perc.append("") # TODO:
                num_open += 1

        # insert the header rows
        raw.loc[0, 2:] = names
        raw.loc[1, 2:] = [str(a) for a in qn]
        raw.loc[2, 2:] = ans_letter
        raw.loc[3, 2:] = [str(a) for a in ans_value]
        raw.loc[4, 2:] = [str(a) for a in ans_perc]

        # sort the index and reset it to be sure that the
        # exams are in the right order and the header is on top
        df = raw.sort_index()

        # TABLE IS READY WITH UPPER FORMULAS

        # Insert the formulas for the open questions
        if num_open > 0:
            df.iloc[5:,-num_open:] = '=IFERROR(VLOOKUP(INDIRECT("A" & ROW()), INDIRECT("'+get_date()+'_" & INDIRECT(ADDRESS(1, COLUMN(), 4)) & "!A:D"), 2, FALSE),0)'


        # insert columns for the grade and the Q score
        df.insert(2, "Q", "")
        df.loc[hdr + 1:, "Q"] = '=max(0,SUMPRODUCT((INDIRECT(ADDRESS(3, COLUMN() + 3) & ":" & ADDRESS(3, COLUMNS($A$1:$1)))<>"O") *INDIRECT(ADDRESS(ROW(), COLUMN() + 3) & ":" & ADDRESS(ROW(), COLUMNS($A$1:$1)))* INDIRECT(ADDRESS(4, COLUMN() + 3) & ":" & ADDRESS(4, COLUMNS($A$1:$1)))))' #'=max(0,SUMPRODUCT(($G$3:$3<>"O") *INDIRECT(ADDRESS(ROW(), COLUMN() + 3) & ":" & ADDRESS(ROW(), COLUMNS($A$1:$1)))* INDIRECT(ADDRESS(4, COLUMN() + 3) & ":" & ADDRESS(4, COLUMNS($A$1:$1)))))'
        # insert columns for the grade and the Q score

        df.insert(3, "O", "")
        df.loc[hdr + 1:, "O"] = '=SUMPRODUCT((INDIRECT(ADDRESS(3, COLUMN()+2) & ":" & ADDRESS(3, COLUMNS($A$1:$1)))="O") * INDIRECT(ADDRESS(ROW(), COLUMN() + 2) & ":" & ADDRESS(ROW(), COLUMNS($A$1:$1)))* INDIRECT(ADDRESS(4, COLUMN() + 2) & ":" & ADDRESS(4, COLUMNS($A$1:$1))))'


        df.insert(4, "T", "")
        df.loc[hdr + 1:, "T"] = '=INDIRECT(ADDRESS(ROW(), COLUMN()-1)) + INDIRECT(ADDRESS(ROW(), COLUMN()-2))'

        #  *** ADD NEW COLUMNS HERE ***

        # Insert the NIA column
        df.insert(2, "NIA", "")

        for exam_id in df.iloc[hdr+1:, 0].tolist():
            symbol, text, _ = nia.get_nia(int(exam_id))
            df.loc[int(exam_id), "NIA"] = symbol + text

        df.insert(3, "NAME", "")
        for exam_id in df.iloc[hdr+1:, 0].tolist():
            symbol, text, num_nia = nia.get_nia(int(exam_id))
            df.loc[int(exam_id), "NAME"] = students_data.get_name(num_nia) if num_nia is not None else ""

        df.insert(4, "SEC", "")
        for exam_id in df.iloc[hdr+1:, 0].tolist():
            symbol, text, num_nia = nia.get_nia(int(exam_id))
            df.loc[int(exam_id), "SEC"] = students_data.get_group(num_nia) if num_nia is not None else ""

        df.iloc[hdr, 0:8] = ["EXAM", "#", "NIA", "NAME", "SEC", "Q", "O", "T"]

        df.to_csv(table_filename, sep='\t', index=False, header=False)


    if args.get("annotate"):
        print(">> Annotating exams")
        questions = Questions(dir_xls + prefix + "questions.csv")
        if not questions.load():
            print(f"ERROR: file {os.path.basename(dir_xls + prefix + 'questions.csv')} not found")
            sys.exit(1)

        for exam in exams:
            print("   Annotating exam {}".format(exam), end="\r")
            filename = dir_publish + "{}{:03d}.pdf".format(date, exam)
            pdf_file = pymupdf.open(filename)
            exam_codes = codes.select(type=Code.TYPE_A, exam=exam)
            for page in pdf_file:

                for annot in page.annots():
                    page.delete_annot(annot)

                this_page = exam_codes.select(page=page.number + 1)
                for code in this_page:
                    if code.marked:
                        x, y = code.get_pos()
                        w, h = code.get_size()
                        r = pymupdf.Rect(xdisp + x*zoom, ydisp + y*zoom, xdisp + x*zoom + w*zoom, ydisp + y*zoom + h*zoom)
                        annot = page.add_rect_annot(r)
                        annot.set_border(width=2)
                        if questions.get_mark_value(code, exam_codes) > 0:
                            annot.set_colors(stroke=(0, 1, 0))
                        else:
                            annot.set_colors(stroke=(1, 0, 0))
                        annot.update()
            pdf_file.save(filename, incremental=True, encryption=PDF_ENCRYPT_KEEP)
        print()

    if args.get("encrypt"):
        dir_encrypt = dir_workspace + os.sep + "results" + os.sep + "encrypted" + os.sep
        utils.makedir( dir_encrypt, clear=True)
        with open(dir_xls + prefix + "password.csv", "w", encoding='utf-8') as f:
            f.write("EXAM ID\tPASSWORD\n")
            for exam in exams:
                print(">> Encrypting exam {}".format(exam), end="\r")
                filename = "{}{:03d}.pdf".format(date, exam)
                file_hash = utils.file_hash(dir_publish + filename, 12)
                pdf_file = pymupdf.open(dir_publish + filename)
                pdf_file.save(dir_encrypt + filename, encryption=pymupdf.PDF_ENCRYPT_AES_256, owner_pw=file_hash, user_pw=file_hash)
                f.write("{}\t{}\n".format(date * 1000 + exam, file_hash))
        print()
    print("All done :)")


if __name__ == '__main__':
    main()
