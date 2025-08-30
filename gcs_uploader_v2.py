'''
@Author : Prabir Saha
Date: 26-08-2025
Time: 13:48
4basecare
'''

import os
import signal
import subprocess
import threading
import time
import tkinter as tk
from tkinter import filedialog, ttk, messagebox
from datetime import datetime
import re

# --- CONFIG ---------------------------------
#GSUTIL_PATH = r"C:\\Users\\DELL\\AppData\\Local\\Google\\Cloud SDK\\google-cloud-sdk\\bin\\gsutil.cmd"
GSUTIL_PATH = r"Path of gsutil"
BUCKET_NAME = "gs://bucket-name" #bucket Name
APP_TITLE = "FQCloudPorter [Batch FASTQs Uploader - GCP] " # Title
WINDOW_SIZE = "1000x850"

# --- GLOBALS ------------------------------------------------------------------------------------------------------
process = None
stop_requested = False
ui_lock = threading.Lock()
start_time_global = None

file_items = {}
all_files = []

# --- UTILS ---------------------------------─
def format_size(num_bytes):
    mb = num_bytes / (1024 * 1024)
    gb = num_bytes / (1024 * 1024 * 1024)
    if gb >= 1:
        return f"{gb:.2f} GB"
    return f"{mb:.2f} MB"

def calculate_folder_info(path):
    total_files, total_size = 0, 0
    for root, _, files in os.walk(path):
        for f in files:
            fp = os.path.join(root, f)
            try:
                total_size += os.path.getsize(fp)
                total_files += 1
            except Exception:
                pass
    return total_files, total_size

def seconds_to_hms(sec):
    sec = max(0, int(sec))
    h = sec // 3600
    m = (sec % 3600) // 60
    s = sec % 60
    return f"{h:02d}:{m:02d}:{s:02d}"

# --- UI CALLBACKS ---------------------------------------------------------------------------------------------─
def browse_folder():
    folder = filedialog.askdirectory()
    if not folder:
        return
    folder_path.set(folder)
    if not folder_name.get():
        folder_name.set(os.path.basename(folder))
    try:
        count, size = calculate_folder_info(folder)
    except Exception:
        count, size = 0, 0
    info_text.set(f"Your Selected Folder: {folder}  Total_Items: {count}   Total_Size: {format_size(size)}")
    clear_logs()
    global all_files
    all_files = []
    for root, _, files in os.walk(folder):
        for f in files:
            full_path = os.path.join(root, f)
            rel_path = os.path.relpath(full_path, folder)
            all_files.append(rel_path)
            append_file_status(rel_path, status="⏳ Pending")

def clear_logs():
    log_text.configure(state="normal")
    log_text.delete(1.0, tk.END)
    log_text.configure(state="disabled")
    for item in file_tree.get_children():
        file_tree.delete(item)
    file_items.clear()

def append_log(text):
    log_text.configure(state="normal")
    log_text.insert(tk.END, text)
    log_text.see(tk.END)
    log_text.configure(state="disabled")

def append_file_status(file, status="⏳ Pending"):
    if file in file_items:
        file_tree.item(file_items[file], values=(file, status))
    else:
        iid = file_tree.insert("", "end", values=(file, status))
        file_items[file] = iid

def set_status_labels(file=None, percent=None, elapsed=None, speed=None, eta=None):
    with ui_lock:
        if file is not None:
            current_file_var.set(file)
        if percent is not None:
            percent_var.set(f"{percent:>3d}%")
            progress_bar["value"] = percent
        if elapsed is not None:
            elapsed_var.set(elapsed)
        if speed is not None:
            speed_var.set(speed)
        if eta is not None:
            eta_var.set(eta)

def upload_folder():
    global process, stop_requested, start_time_global
    local_path = folder_path.get().strip()
    dest_folder = folder_name.get().strip()

    if not local_path:
        messagebox.showerror("Missing Folder", "Please select a folder to upload.")
        return
    if not dest_folder:
        messagebox.showerror("Missing Destination", "Please enter a destination folder name.")
        return
    if not os.path.isdir(local_path):
        messagebox.showerror("Invalid Path", "Selected folder path is not valid.")
        return

    if not all_files:
        messagebox.showerror("No Files", "No files found to upload.")
        return

    stop_requested = False
    bucket_path = f"{BUCKET_NAME}/{dest_folder}"
    log_file = os.path.join(local_path, "Batch_upload_log.txt")

    start_time_global = time.time()
    set_status_labels(file="Starting…", percent=0, elapsed="00:00:00", speed="—", eta="—")
    status_label.configure(text="Uploading", foreground="#136f63")
    progress_bar.configure(mode="determinate", maximum=100, value=0)
    upload_btn.configure(state="disabled")
    cancel_btn.configure(state="normal")

    def stream_upload():
        global process, stop_requested
        total_files = len(all_files)
        completed_files = 0

        try:
            with open(log_file, "a", buffering=1, encoding="utf-8") as logf:
                ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                logf.write(f"[{ts}] START upload: {local_path} -> {bucket_path}\n")

                for rel_path in all_files:
                    if stop_requested:
                        break
                    full_src = os.path.join(local_path, rel_path)
                    dst = f"{bucket_path}/{rel_path.replace(os.sep,'/')}"

                    append_file_status(rel_path, status="⏫ Uploading")
                    set_status_labels(file=rel_path)

                    command = [GSUTIL_PATH, "-o", "GSUtil:parallel_composite_upload_threshold=150M", "cp", full_src, dst]

                    creationflags = 0
                    if os.name == "nt":
                        creationflags = subprocess.CREATE_NEW_PROCESS_GROUP | subprocess.CREATE_NO_WINDOW

                    process = subprocess.Popen(
                        command,
                        stdout=subprocess.PIPE,
                        stderr=subprocess.STDOUT,
                        universal_newlines=True,
                        bufsize=1,
                        creationflags=creationflags
                    )

                    for raw in process.stdout:
                        line = raw.rstrip("\n")
                        ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                        logf.write(f"[{ts}] {line}\n")
                        append_log(line + "\n")

                        # --- Improved Parsing of gsutil output for speed & ETA ---
                        if re.search(r"\d+(\.\d+)?\s*(KiB/s|MiB/s|GiB/s)", line):
                            speed_match = re.search(r"(\d+(\.\d+)?\s*(?:[KMG]iB/s))", line)
                            eta_match = re.search(r"(\d{2}:\d{2}:\d{2})", line)
                            percent_val = None

                            # Extract % from [X / Y] format if available
                            size_match = re.search(r"\[(.*?)\/(.*?)\]", line)
                            if size_match:
                                try:
                                    done = size_match.group(1).strip()
                                    total = size_match.group(2).strip()
                                    done_bytes = parse_size(done)
                                    total_bytes = parse_size(total)
                                    percent_val = int((done_bytes / total_bytes) * 100)
                                except Exception:
                                    percent_val = None

                            speed_val = speed_match.group(1) if speed_match else "—"
                            eta_val = eta_match.group(1) if eta_match else "—"
                            elapsed_global = seconds_to_hms(time.time() - start_time_global)

                            set_status_labels(percent=percent_val if percent_val else None,
                                              elapsed=elapsed_global,
                                              speed=speed_val,
                                              eta=eta_val)

                    process.wait()
                    if process.returncode == 0:
                        append_file_status(rel_path, status="✅ Done")
                    else:
                        append_file_status(rel_path, status="❌ Failed")

                    completed_files += 1
                    percent = int(completed_files * 100 / total_files)
                    elapsed = seconds_to_hms(time.time() - start_time_global)
                    set_status_labels(percent=percent, elapsed=elapsed)

                if stop_requested:
                    status_label.configure(text="Upload Cancelled", foreground="#c1121f")
                    append_log("Upload cancelled by user.\n")
                else:
                    if completed_files == total_files:
                        status_label.configure(text="Upload Finished", foreground="#136f63")
                        append_log("Upload Completed Successfully ✅\n")
                    else:
                        status_label.configure(text="Upload Incomplete", foreground="#c1121f")
                        append_log("Some files failed or upload stopped ❌\n")

        except Exception as e:
            status_label.configure(text="Upload Error", foreground="#c1121f")
            append_log(f"Error: {e}\n")
        finally:
            upload_btn.configure(state="normal")
            cancel_btn.configure(state="disabled")
            process = None

    def parse_size(s):
        """Convert '1.2 GiB' → bytes."""
        s = s.replace(" ", "")
        match = re.match(r"([\d\.]+)([KMG]iB)", s)
        if not match:
            return float(s)
        val, unit = float(match.group(1)), match.group(2)
        if unit == "KiB":
            return val * 1024
        if unit == "MiB":
            return val * 1024 * 1024
        if unit == "GiB":
            return val * 1024 * 1024 * 1024
        return val

    threading.Thread(target=stream_upload, daemon=True).start()

def cancel_upload():
    global process, stop_requested
    if process is None:
        messagebox.showinfo("Cancel", "No upload in progress.")
        return
    stop_requested = True
    append_log("\nCancelling upload…\n")
    try:
        if os.name == "nt":
            process.send_signal(signal.CTRL_BREAK_EVENT)
        else:
            process.terminate()
    except Exception:
        try:
            process.terminate()
        except Exception:
            pass
    def watchdog():
        time.sleep(3)
        if process and process.poll() is None:
            try:
                process.kill()
            except Exception:
                pass
    threading.Thread(target=watchdog, daemon=True).start()

def refresh_app():
    """Refresh UI & clear selections with confirmation."""
    confirm = messagebox.askyesno("Confirm Refresh", "Are you sure you want to refresh and clear all selections?")
    if not confirm:
        return
    folder_path.set("")
    folder_name.set("")
    info_text.set("")
    clear_logs()
    set_status_labels(file="—", percent=0, elapsed="00:00:00", speed="—", eta="—")
    status_label.configure(text="Idle", foreground="#6b7280")
    progress_bar.configure(value=0)

# --- UI ---------------------------------------
root = tk.Tk()
root.title(APP_TITLE)
root.geometry(WINDOW_SIZE)

style = ttk.Style()
try:
    style.theme_use("clam")
except Exception:
    pass

style.configure("Header.TLabel", font=("Segoe UI", 12, "bold"))
style.configure("Big.TLabel", font=("Segoe UI", 28, "bold"))
style.configure("Key.TLabel", font=("Segoe UI", 10))
style.configure("Value.TLabel", font=("Segoe UI", 12, "bold"))
style.configure("Status.TLabel", font=("Segoe UI", 11, "bold"))

folder_path = tk.StringVar()
folder_name = tk.StringVar()
info_text = tk.StringVar()
current_file_var = tk.StringVar(value="—")
percent_var = tk.StringVar(value="0%")
speed_var = tk.StringVar(value="—")
eta_var = tk.StringVar(value="—")
elapsed_var = tk.StringVar(value="00:00:00")

ttk.Label(root, text="Hi Lab 👋🧬", style="Header.TLabel", foreground="#136f63").pack(anchor="w", padx=16, pady=(8, 2))
ttk.Label(root, text="FQCloudPorter : FASTQ transfer to Google Cloud", style="Header.TLabel").pack(anchor="w", padx=16)
ttk.Separator(root).pack(fill="x", padx=12, pady=(0, 10))

inp = ttk.Frame(root); inp.pack(fill="x", padx=16)
ttk.Button(inp, text="Browse Folder", command=browse_folder).grid(row=0, column=0, padx=(0, 8), pady=6, sticky="w")
ttk.Entry(inp, textvariable=folder_path, width=70).grid(row=0, column=1, padx=(0, 8), pady=6, sticky="we")
inp.grid_columnconfigure(1, weight=1)
ttk.Label(inp, text="Destination folder in bucket:", style="Key.TLabel").grid(row=1, column=0, sticky="w")
ttk.Entry(inp, textvariable=folder_name, width=40).grid(row=1, column=1, sticky="w")

ttk.Label(root, textvariable=info_text, foreground="#1d4ed8").pack(anchor="w", padx=16, pady=(4, 10))

btns = ttk.Frame(root); btns.pack(fill="x", padx=16, pady=(0, 8))
upload_btn = ttk.Button(btns, text="Upload", command=upload_folder)
cancel_btn = ttk.Button(btns, text="Cancel", command=cancel_upload, state="disabled")
refresh_btn = ttk.Button(btns, text="Refresh", command=refresh_app)
upload_btn.grid(row=0, column=0, padx=(0, 8))
cancel_btn.grid(row=0, column=1, padx=(0, 8))
refresh_btn.grid(row=0, column=2, padx=(0, 8))

panel = ttk.Frame(root); panel.pack(fill="x", padx=16, pady=8, ipady=6)
ttk.Label(panel, text="Current File:", style="Key.TLabel").grid(row=0, column=0, sticky="w")
ttk.Label(panel, textvariable=current_file_var, style="Value.TLabel").grid(row=0, column=1, sticky="w")
ttk.Label(panel, textvariable=percent_var, style="Big.TLabel", foreground="#111827").grid(row=0, column=2, rowspan=2, sticky="e")

progress_bar = ttk.Progressbar(root, length=800, mode="determinate", maximum=100, value=0)
progress_bar.pack(padx=16, pady=(6, 8), fill="x")

metrics = ttk.Frame(root); metrics.pack(fill="x", padx=16, pady=(0, 8))
def metric(label, var, col):
    ttk.Label(metrics, text=label, style="Key.TLabel").grid(row=0, column=col*2)
    ttk.Label(metrics, textvariable=var, style="Value.TLabel").grid(row=0, column=col*2+1, padx=(6, 20))
metric("Elapsed:", elapsed_var, 0)
metric("Speed:", speed_var, 1)
metric("ETA:", eta_var, 2)

status_label = ttk.Label(root, text="Idle", style="Status.TLabel", foreground="#6b7280")
status_label.pack(anchor="w", padx=16, pady=(0, 6))

toggle_frame = ttk.Frame(root); toggle_frame.pack(fill="x", padx=16)
def show_file_status(): file_frame.tkraise()
def show_gsutil_log(): log_frame.tkraise()
ttk.Button(toggle_frame, text="File Upload Status", command=show_file_status).grid(row=0, column=0, padx=4, pady=4)
ttk.Button(toggle_frame, text="Gsutil Output", command=show_gsutil_log).grid(row=0, column=1, padx=4, pady=4)

container = ttk.Frame(root); container.pack(fill="both", expand=True, padx=16, pady=8)
container.grid_rowconfigure(0, weight=1); container.grid_columnconfigure(0, weight=1)

file_frame = ttk.Frame(container); file_frame.grid(row=0, column=0, sticky="nsew")
file_tree = ttk.Treeview(file_frame, columns=("File", "Status"), show="headings")
file_tree.heading("File", text="File"); file_tree.heading("Status", text="Status")
file_tree.pack(fill="both", expand=True)

log_frame = ttk.Frame(container); log_frame.grid(row=0, column=0, sticky="nsew")
log_text = tk.Text(log_frame, height=14, wrap="none"); log_text.pack(side="left", fill="both", expand=True)
log_text.configure(state="disabled")
scroll_y = ttk.Scrollbar(log_frame, orient="vertical", command=log_text.yview)
scroll_x = ttk.Scrollbar(log_frame, orient="horizontal", command=log_text.xview)
log_text.configure(yscrollcommand=scroll_y.set, xscrollcommand=scroll_x.set)
scroll_y.pack(side="right", fill="y"); scroll_x.pack(side="bottom", fill="x")

file_frame.tkraise()

# --- Support Message ---
ttk.Label(root, text="If you are facing any issue while data upload, please contact prabir@4basecare.com",
          foreground="#c1121f").pack(anchor="center", pady=6)

root.mainloop()
