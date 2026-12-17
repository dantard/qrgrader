import argparse
import importlib.resources
import os
import shutil
import sys
from datetime import date, datetime

import yaml

from qrgrader.common import check_workspace, get_date, get_workspace_paths_with_config
from qrgrader.encrypt import decrypt
from qrgrader.gdrive import GDrive
from qrgrader.secret import get_secret
from qrgrader.utils import makedir


# personal Google login files: never uploaded to the shared Drive folder
SECRET_FILES = ["client_secret.json", "credentials.json", "token.json"]


def workspace_path(path):
    # absolute, OS-native path of a path written relative to the workspace root
    return os.path.normpath(os.path.join(os.getcwd(), path))


def get_resource(name):
    with importlib.resources.files("qrgrader").joinpath("latex" + os.sep + name).open("r", encoding='utf-8') as f:
        return f.read()


def get_gdrive(verbose=False, dry_run=False):
    if not os.path.exists("config" + os.sep + "client_secret.json"):
        makedir("config")
        secret = get_secret()
        passwd = input("Enter password for QRGrader secret: ")
        try:
            client_secrets_json = decrypt(secret, passwd)
            with open("config" + os.sep + "client_secret.json", "w", encoding='utf-8') as f:
                f.write(client_secrets_json)
        except Exception as e:
            print("Password incorrect. You may request a password to dantard@unizar.es", e)
            sys.exit(1)

    return GDrive(config_dir="config", verbose=verbose, dry_run=dry_run)

def upload_summary(drive):
    print(
        f"Uploaded {len(drive.stats['uploaded'])} files, up-to-date {len(drive.stats['up_to_date'])} files, skipped {len(drive.stats['skipped'])} files.")
    if len(drive.stats["conflict"]) > 0:
        print("There are conflicts:")
        for path in drive.stats["conflict"]:
            print(f" - {path}")

def download_summary(drive):
    print(
        f"Downloaded {len(drive.stats['downloaded'])} files, up-to-date {len(drive.stats['up_to_date'])} files, skipped {len(drive.stats['skipped'])} files.")
    if len(drive.stats["conflict"]) > 0:
        print("There are conflicts:")
        for path in drive.stats["conflict"]:
            print(f" - {path}")

def show_dir(drive, folder_id, prefix=""):
    entries = drive.gdrive.ListFile({'q': f"'{folder_id}' in parents and trashed=false"}).GetList()
    entries = sorted(entries, key=lambda e: e['title'])
    for i, entry in enumerate(entries):
        last = i == len(entries) - 1
        is_folder = entry['mimeType'] == "application/vnd.google-apps.folder"
        print(f"{prefix}{'└── ' if last else '├── '}{entry['title']}{'/' if is_folder else ''}  [{entry['id']}]")
        if is_folder:
            show_dir(drive, entry['id'], prefix + ("    " if last else "│   "))

def main():
    parser = argparse.ArgumentParser(description="Create a qrgrader workspace and sync it with Google Drive.")
    parser.add_argument('-c', '--create', help='Create workspace', action='store_true')
    parser.add_argument('-d', '--date', help='Workspace date as YYMMDD (with -c)', default=None)
    parser.add_argument("-i", "--folder-id", default=None, help="Drive folder ID to upload/download from")
    parser.add_argument("--upload", action="store_true", help="Create workspace online")
    parser.add_argument("--clone", action="store_true", help="Clone workspace")
    parser.add_argument("--minimal", action="store_true", help="Download minimum needed files")
    parser.add_argument("--commit", default=None, nargs="+",help="Upload specific files")
    parser.add_argument("--push", action="store_true", help="Upload local changes to Drive")
    parser.add_argument("--pull", action="store_true", help="Download remote changes from Drive")
    parser.add_argument("--links", action="store_true", help="Save name, name without extension and download link of the files in the Drive folder to results/xls/<date>_links.csv")
    parser.add_argument("--show-dir", action="store_true", help="Show the Drive directory tree with file and folder IDs")
    parser.add_argument("--force", action="store_true", help="Force action for super user")
    parser.add_argument("-s", "--silent", action="store_true", help="Print only the summary, not every file")
    parser.add_argument("--dry", action="store_true", help="Execute a dry run without uploading or downloading files")
    args = parser.parse_args()

    if args.date is not None and not args.create:
        print("ERROR: -d/--date only has effect together with -c/--create. Use -c -d YYMMDD to create a workspace.")
        sys.exit(1)

    if args.create:
        args.date = args.date or date.today().strftime("%y%m%d")
        try:
            if len(args.date) != 6:
                raise ValueError
            datetime.strptime(args.date, "%y%m%d")
        except ValueError:
            print(f"ERROR: invalid date {args.date}, use YYMMDD (e.g. 250312).")
            sys.exit(1)

        directories = get_workspace_paths_with_config(os.getcwd() + os.sep + "qrgrading-" + args.date)

        for directory in directories:
            if not os.path.exists(directory):
                os.makedirs(directory, exist_ok=True)

        dir_workspace, dir_data, dir_scanned, dir_generated, dir_xls, dir_publish, dir_source, dir_config = directories

        with open(dir_source + "main.tex", "w", encoding='utf-8') as f:
            f.write(get_resource("main.tex"))

        with open(dir_source + "qrgrader.sty", "w", encoding='utf-8') as f:
            f.write(get_resource("qrgrader.sty"))

        # Questions loaded by main.tex with \addquestion. Those of the user are not replaced
        makedir(dir_source + "quiz")
        for name in ("sample-question.tex", "sample-group.tex"):
            filename = dir_source + "quiz" + os.sep + name
            if not os.path.exists(filename):
                with open(filename, "w", encoding='utf-8') as f:
                    f.write(get_resource("quiz" + os.sep + name))

        config={"workbook": "none", "folder_id": "none", "su": "*", "owners": {}}
        with open(dir_config + "config.yaml", "w", encoding='utf-8') as f:
            yaml.dump(config, f)

        print(f"Workspace qrgrading-{args.date} created successfully.")
        return

    excluded = {"files": list(SECRET_FILES), "folders": []}

    if args.minimal:
        excluded["folders"].extend(["generated", "scanned", "source", "encrypted"])
        excluded["files"].extend(["~"])

    if args.clone:
        if check_workspace():
            print("ERROR: --clone must be run outside a workspace directory")
            sys.exit(1)
        if not args.folder_id:
            print("ERROR: --clone needs the workspace folder ID: -i <FOLDER_ID>")
            sys.exit(1)
        drive = get_gdrive(not args.silent, args.dry)
        print("User: {}".format(drive.get_current_user()))
        created = drive.download_directory(args.folder_id, ".", excluded=excluded)
        if args.dry:
            download_summary(drive)
            print("Dry run: nothing was downloaded.")
            return
        dest_config_dir = str(created) + os.sep + "config" + os.sep
        os.makedirs(dest_config_dir, exist_ok=True)
        shutil.move("config" + os.sep + "client_secret.json", dest_config_dir +  "client_secret.json")
        shutil.move("config" + os.sep + "credentials.json", dest_config_dir + "credentials.json")
        shutil.rmtree("config")
        download_summary(drive)
        print(f"Workspace {created} cloned successfully.")
        return

    if not check_workspace():
        print("ERROR: qrworkspace must be run from a workspace directory unless cloning a workspace")
        sys.exit(1)

    dir_workspace, dir_data, _, dir_generated, dir_xls, _, dir_source, dir_config = get_workspace_paths_with_config(os.getcwd())

    drive = get_gdrive(not args.silent, args.dry)
    if os.path.exists(dir_config + "config.yaml"):
        with open(dir_config + "config.yaml", "r", encoding='utf-8') as f:
            config = yaml.safe_load(f) or {}
    else:
        config = {"workbook": "none", "folder_id": "none", "owners": {}}

    original_config = dict(config)

    name, email = drive.get_current_user()
    owners = config.get("owners", {})
    is_superuser = (email == config.get("su") and args.force) or config.get("su") == "*"
    has_wildcard = "*" in owners.get(email, [])

    if args.folder_id and not (args.links or args.show_dir):
        config["folder_id"] = args.folder_id

    folder_id = args.folder_id or config.get("folder_id")
    if (args.push or args.pull or args.commit or args.links or args.show_dir) and folder_id in (None, "none"):
        print("ERROR: no Drive folder ID: run --upload first, or pass -i <FOLDER_ID>")
        sys.exit(1)

    if args.upload:
        # if the user is not in owners or does not have "*" permission,
        # and is not the superuser with force flag, deny upload

        if not (is_superuser or has_wildcard):
            print(f"ERROR: User {email} does not have permission to upload this workspace.")
            sys.exit(1)

        folder_id = drive.upload_directory(dir_workspace, parent_id=args.folder_id or "root", exclude=excluded)
        if folder_id:  # None in a dry run when the folder does not exist yet
            config["folder_id"] = folder_id
        upload_summary(drive)

    elif args.push:
        if is_superuser or has_wildcard:
            included = None
        elif email in owners:
            included, excluded = [workspace_path(path) for path in owners.get(email, [])], {"files": SECRET_FILES}
        else:
            print(f"ERROR: User {email} does not have permission to upload this workspace.")
            sys.exit(1)

        drive.update_upload(folder_id, dir_workspace, exclude=excluded, include=included)
        upload_summary(drive)


    elif args.pull:
        if not (is_superuser or has_wildcard):
            # keep the user's own files: do not overwrite them with the remote copies
            excluded["files"].extend(workspace_path(path) for path in owners.get(email, []))

        drive.update_download(folder_id, dir_workspace, excluded=excluded)
        download_summary(drive)

    elif args.commit:
        if not (is_superuser or has_wildcard):
            if email not in owners:
                print(f"ERROR: User {email} does not have permission to upload this workspace.")
                sys.exit(1)
            allowed = [workspace_path(path) for path in owners[email]]
            denied = [path for path in args.commit if workspace_path(path) not in allowed]
            if denied:
                print(f"ERROR: User {email} does not have permission to upload: {', '.join(denied)}")
                sys.exit(1)
        include = [workspace_path(path) for path in args.commit]
        drive.update_upload(folder_id, dir_workspace, exclude={"files": SECRET_FILES}, include=include)
        upload_summary(drive)

    elif args.links:
        files = drive.gdrive.ListFile({'q': f"'{folder_id}' in parents and trashed=false"}).GetList()
        files = [file for file in files if 'webContentLink' in file]  # folders and Google Docs have no download link
        filename = dir_xls + get_date() + "_links.csv"
        with open(filename, "w", encoding='utf-8') as f:
            for file in sorted(files, key=lambda e: e['title']):
                f.write(f"{file['title']}\t{os.path.splitext(file['title'])[0]}\t{file['webContentLink']}\n")
        print(f"Saved {len(files)} links to {filename}")

    elif args.show_dir:
        print(f"./  [{folder_id}]")
        show_dir(drive, folder_id)

    if config != original_config and not args.dry:
        with open(dir_config + "config.yaml", "w", encoding='utf-8') as f:
            yaml.dump(config, f)

    print("Done :)")

if __name__ == "__main__":
    main()
