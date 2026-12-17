import os  # Added by Claude: for remove_aux
import shutil
import subprocess
import sys
import threading
from multiprocessing import Process

from pymupdf import pymupdf


class Done:
    def __init__(self):
        self.done = 0
        self.mutex = threading.Lock()

    def inc_done(self):
        self.mutex.acquire()
        self.done = self.done + 1
        self.mutex.release()

    def get_done(self):
        return self.done


class Generator(Process):
    def __init__(self, semaphore, filename, uniqueid, **kwargs):
        super().__init__()
        self.uniqueid = uniqueid
        self.dir_generated = kwargs.get("dir_generated", "../..")
        self.source_filename = filename
        self.dir_temp_generator = kwargs.get("dir_temp_generator", "../..")
        self.desired_pages = kwargs.get("desired_pages", -1)
        self.verbose = kwargs.get("verbose", False)
        self.dir_source = kwargs.get("dir_source", "../..")
        self.semaphore = semaphore

    def run(self):
        process = subprocess.Popen(['xelatex',
                                    '-interaction', 'nonstopmode',
                                    '-halt-on-error',
                                    '-output-directory', '{}'.format(self.dir_temp_generator),
                                    '-jobname', '{}'.format(self.uniqueid),
                                    '\\newcommand{{\\uniqueid}}{{{:s}}}\\input{{{:s}}}"'.format(self.uniqueid,
                                                                                                self.source_filename.replace("\\", "/"))],
                                   stdout=subprocess.PIPE,
                                   # Added by Claude: the error output (e.g. 'stringstring...' of the
                                   # tools that draw the codes) went straight to the terminal
                                   stderr=subprocess.STDOUT,
                                   universal_newlines=True,
                                   cwd=self.dir_source)

        lines = []  # Added by Claude: to show the end of the output if LaTeX fails
        while True:
            output = process.stdout.readline()
            lines.append(output)  # Added by Claude
            self.verbose and print(output.strip())
            if "MATCODE" in output.strip():
                print(output)

            # Do something else
            return_code = process.poll()
            if return_code is not None:
                if return_code == 0:
                    this_one_done = True
                    if self.desired_pages != -1:
                        the_pdf = pymupdf.open(self.dir_temp_generator + str(self.uniqueid) + ".pdf")
                        if the_pdf.page_count != self.desired_pages:
                            this_one_done = False
                            print("Discarding exam {} ({} pages)".format(self.uniqueid, the_pdf.page_count))

                    if this_one_done:
                        shutil.move(self.dir_temp_generator + str(self.uniqueid) + ".pdf", self.dir_generated + str(self.uniqueid) + ".pdf")
                    else:
                        self.remove_aux()  # Added by Claude: see remove_aux

                else:
                    print(" * ERROR: Exam {} generation has finished with return code: {}".format(self.uniqueid, return_code))
                    self.remove_aux()  # Added by Claude: see remove_aux
                # Process has finished, read rest of the output
                for output in process.stdout.readlines():
                    lines.append(output)  # Changed by Claude: printed below
                    self.verbose and print(output.strip())
                # Added by Claude: the lines read before the end were lost, so the error
                # was not shown. Now the last ones are, from the first error (!) if any
                if return_code != 0 and not self.verbose:
                    errors = [i for i, line in enumerate(lines) if line.startswith("!")]
                    start = errors[0] if errors else len(lines) - 20
                    print("".join(lines[max(0, start):start + 20]).rstrip())

                break
        self.semaphore.release()

    # Added by Claude: the .aux of a discarded (-P) or failed exam was read to create
    # generated.csv, which then had the codes of exams that do not exist
    def remove_aux(self):
        aux = self.dir_temp_generator + str(self.uniqueid) + ".aux"
        if os.path.exists(aux):
            os.remove(aux)
