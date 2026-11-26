"""JarvisSetup: the installer. Made by Nur Al Mahtab.

GUI wizard (Welcome, Licence, Options, Installing, Finished) or silent:
    JarvisSetup.exe /S [/D=C:\\Some\\Folder] [--no-shortcuts] [--desktop] [--autostart] [--no-launch]
Per-user: no administrator rights needed. Installs to %LOCALAPPDATA%\\Programs\\Jarvis Live by default.
It never deletes or overwrites a folder unless that folder already holds a Jarvis install.
"""
from __future__ import annotations
import queue, shutil, subprocess, sys, threading, winreg, zipfile
from pathlib import Path

from common import (APP, AUTHOR, CREDIT, DEFAULT_DIR, EXE, FOLDER, NO_WINDOW, RUN_KEY, RUN_NAME, UNINSTALL_KEY, VERSION,
                    WAKE_EXE, WAKE_RUN_NAME,
                    desktop_link, kill_running, start_menu_link)


def resource(name: str) -> Path:
    return Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent)) / name


def is_our_install(d: Path) -> bool:
    return (d / EXE).exists() and (d / "_internal").exists()


def check_destination(d: Path):
    d = d.resolve()
    if d == Path(d.anchor) or len(d.parts) < 3:
        return "Please choose a folder, not a drive root."
    if d.exists() and any(d.iterdir()) and not is_our_install(d):
        return "That folder already has other files in it. Choose an empty folder, or a new one (for example ...\\Jarvis Live)."
    return None


def make_shortcut(link: Path, target: Path, workdir: Path) -> None:
    link.parent.mkdir(parents=True, exist_ok=True)
    ps = ("$s=(New-Object -ComObject WScript.Shell).CreateShortcut('%s');$s.TargetPath='%s';$s.WorkingDirectory='%s';"
          "$s.IconLocation='%s';$s.Description='%s';$s.Save()") % (link, target, workdir, target, f"{APP} - {CREDIT}")
    subprocess.run(["powershell", "-NoProfile", "-Command", ps], check=True, capture_output=True, creationflags=NO_WINDOW)


def dir_size_kb(d: Path) -> int:
    return int(sum(f.stat().st_size for f in d.rglob("*") if f.is_file()) / 1024)


def install(dest: Path, payload: Path, start_menu=True, desktop=False, autostart=False, wake=True,
            progress=lambda f, t: None) -> None:
    problem = check_destination(dest)
    if problem:
        raise RuntimeError(problem)
    kill_running()
    if is_our_install(dest):                       # upgrade: replace program files, keep nothing stale
        shutil.rmtree(dest, ignore_errors=True)
    dest.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(payload) as z:
        infos = z.infolist()
        root = dest.resolve()
        for i, info in enumerate(infos):
            out = (dest / info.filename).resolve()
            if root not in out.parents and out != root:    # never write outside the install folder
                raise RuntimeError("The installer package is damaged.")
            z.extract(info, dest)
            if i % 25 == 0:
                progress(i, len(infos))
    progress(len(infos), len(infos))
    exe = dest / EXE
    if start_menu:
        make_shortcut(start_menu_link(), exe, dest)
    if desktop:
        make_shortcut(desktop_link(), exe, dest)
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, UNINSTALL_KEY) as k:
        for name, val in (("DisplayName", FOLDER), ("DisplayVersion", VERSION), ("Publisher", AUTHOR),
                          ("InstallLocation", str(dest)), ("DisplayIcon", str(exe)),
                          ("UninstallString", f'"{dest / "Uninstall.exe"}"'), ("Comments", CREDIT)):
            winreg.SetValueEx(k, name, 0, winreg.REG_SZ, val)
        winreg.SetValueEx(k, "EstimatedSize", 0, winreg.REG_DWORD, dir_size_kb(dest))
        winreg.SetValueEx(k, "NoModify", 0, winreg.REG_DWORD, 1)
        winreg.SetValueEx(k, "NoRepair", 0, winreg.REG_DWORD, 1)
    if autostart:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_SET_VALUE) as k:
            winreg.SetValueEx(k, RUN_NAME, 0, winreg.REG_SZ, f'"{exe}"')
    if wake and (dest / WAKE_EXE).exists():                 # the "Hey Jarvis" listener starts with Windows
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_SET_VALUE) as k:
            winreg.SetValueEx(k, WAKE_RUN_NAME, 0, winreg.REG_SZ, f'"{dest / WAKE_EXE}"')


def launch(dest: Path, wake=False) -> None:
    if wake and (dest / WAKE_EXE).exists():
        subprocess.Popen([str(dest / WAKE_EXE)], cwd=str(dest), creationflags=0x00000008 | 0x00000200, close_fds=True)
    subprocess.Popen([str(dest / EXE)], cwd=str(dest), creationflags=0x00000008 | 0x00000200, close_fds=True)


def silent(argv) -> int:
    dest = DEFAULT_DIR
    for a in argv:
        if a.upper().startswith("/D="):
            dest = Path(a[3:].strip('"'))
    payload = Path(argv[argv.index("--payload") + 1]) if "--payload" in argv else resource("payload.zip")
    try:
        install(dest, payload, start_menu="--no-shortcuts" not in argv, desktop="--desktop" in argv, autostart="--autostart" in argv,
                wake="--no-wake" not in argv)
    except Exception as e:
        print("install failed:", e)
        return 2
    if "--no-launch" not in argv:
        launch(dest, wake="--no-wake" not in argv)
    return 0


def wizard() -> int:
    import tkinter as tk
    from tkinter import filedialog, messagebox, ttk

    BG, INK, SUB, ACC = "#F5F8FB", "#0A121C", "#5F6F7B", "#0A9BD6"
    root = tk.Tk()
    root.title(f"{APP} Setup")
    root.geometry("600x470")
    root.resizable(False, False)
    root.configure(bg=BG)
    try:
        root.iconbitmap(str(resource("jarvis.ico")))
    except Exception:
        pass
    style = ttk.Style(root)
    style.theme_use("clam")
    style.configure("TButton", padding=(18, 8), font=("Segoe UI", 10))
    style.configure("Accent.TButton", background=INK, foreground="white", font=("Segoe UI", 10, "bold"))
    style.map("Accent.TButton", background=[("active", "#1c3345")])
    style.configure("TCheckbutton", background=BG, font=("Segoe UI", 10))
    style.configure("Horizontal.TProgressbar", troughcolor="#D5DEE6", background=ACC, thickness=10)

    hdr = tk.Canvas(root, width=600, height=96, bg="#05090F", highlightthickness=0)
    hdr.pack(fill="x")
    for r, col in ((34, "#06203A"), (26, "#08467A"), (18, "#0A84C8"), (10, "#7FE3FF")):    # the glowing orb
        hdr.create_oval(70 - r, 48 - r, 70 + r, 48 + r, fill=col, outline="")
    hdr.create_text(120, 40, text="JARVIS", fill="#DCF5FF", font=("Segoe UI", 24, "bold"), anchor="w")
    hdr.create_text(122, 72, text="Think it. Say it. Done.", fill="#4FD8FF", font=("Segoe UI", 10), anchor="w")
    body = tk.Frame(root, bg=BG)
    body.pack(fill="both", expand=True, padx=34, pady=(18, 0))
    foot = tk.Frame(root, bg=BG)
    foot.pack(fill="x", padx=34, pady=(0, 16))
    tk.Label(foot, text=CREDIT, bg=BG, fg=ACC, font=("Segoe UI", 9, "bold")).pack(side="left")
    nxt = ttk.Button(foot, text="Next", style="Accent.TButton")
    nxt.pack(side="right")
    back = ttk.Button(foot, text="Back")
    back.pack(side="right", padx=8)

    state = {"page": 0, "dir": tk.StringVar(value=str(DEFAULT_DIR)), "menu": tk.BooleanVar(value=True),
             "desk": tk.BooleanVar(value=True), "auto": tk.BooleanVar(value=False), "wake": tk.BooleanVar(value=True), "launch": tk.BooleanVar(value=True)}
    q: queue.Queue = queue.Queue()

    def clear():
        for w in body.winfo_children():
            w.destroy()

    def title(t, sub=""):
        tk.Label(body, text=t, bg=BG, fg=INK, font=("Segoe UI", 15, "bold"), anchor="w").pack(fill="x")
        if sub:
            tk.Label(body, text=sub, bg=BG, fg=SUB, font=("Segoe UI", 10), anchor="w", justify="left", wraplength=530).pack(fill="x", pady=(2, 10))

    def page_welcome():
        title(f"Welcome to {APP}", "A voice-controlled AI desktop assistant.")
        tk.Label(body, bg=BG, fg=INK, font=("Segoe UI", 10), justify="left", anchor="w", wraplength=530,
                 text=("This installs Jarvis for you only. No administrator rights are needed.\n\n"
                       "On first start Jarvis asks for a free Google Gemini API key (aistudio.google.com/apikey) and lets you "
                       "choose its name, so you can call it anything you like.\n\nClick Next to continue.")).pack(fill="x")
        back.state(["disabled"]); nxt.configure(text="Next")

    def page_license():
        title("Licence", "Please read this before installing.")
        txt = tk.Text(body, height=12, wrap="word", font=("Segoe UI", 9), bg="white", relief="flat", highlightthickness=1,
                      highlightbackground="#D0D8E0")
        txt.insert("1.0", resource("LICENSE").read_text(encoding="utf-8"))
        txt.configure(state="disabled")
        txt.pack(fill="both", expand=True)
        back.state(["!disabled"]); nxt.configure(text="I agree")

    def page_options():
        title("Where to install", "")
        row = tk.Frame(body, bg=BG); row.pack(fill="x")
        ttk.Entry(row, textvariable=state["dir"], font=("Segoe UI", 10)).pack(side="left", fill="x", expand=True, ipady=4)
        ttk.Button(row, text="Browse...", command=lambda: state["dir"].set(
            filedialog.askdirectory(initialdir=str(DEFAULT_DIR.parent)) or state["dir"].get())).pack(side="left", padx=(8, 0))
        tk.Label(body, text="", bg=BG).pack()
        ttk.Checkbutton(body, text="Add a Start menu shortcut", variable=state["menu"]).pack(anchor="w", pady=2)
        ttk.Checkbutton(body, text="Add a Desktop shortcut", variable=state["desk"]).pack(anchor="w", pady=2)
        ttk.Checkbutton(body, text=f"Start {APP} with Windows", variable=state["auto"]).pack(anchor="w", pady=2)
        ttk.Checkbutton(body, text='Open Jarvis when I say "Hey Jarvis" (small background listener)',
                        variable=state["wake"]).pack(anchor="w", pady=2)
        tk.Label(body, bg=BG, fg=SUB, font=("Segoe UI", 9), justify="left", anchor="w", wraplength=530,
                 text="About 1.5 GB of disk space.").pack(fill="x", pady=(14, 0))
        back.state(["!disabled"]); nxt.configure(text="Install")

    def page_install():
        title(f"Installing {APP}", "Copying files. This takes a minute or two.")
        bar = ttk.Progressbar(body, mode="determinate", maximum=100); bar.pack(fill="x", pady=14)
        status = tk.Label(body, text="Preparing...", bg=BG, fg=SUB, font=("Segoe UI", 9), anchor="w"); status.pack(fill="x")
        back.state(["disabled"]); nxt.state(["disabled"])
        dest = Path(state["dir"].get())

        def work():
            try:
                install(dest, resource("payload.zip"), state["menu"].get(), state["desk"].get(), state["auto"].get(),
                        state["wake"].get(), progress=lambda f, t: q.put(("p", f, t)))
                q.put(("ok",))
            except Exception as e:
                q.put(("err", str(e)))
        threading.Thread(target=work, daemon=True).start()

        def poll():
            try:
                while True:
                    m = q.get_nowait()
                    if m[0] == "p":
                        bar["value"] = 100 * m[1] / max(1, m[2]); status.configure(text=f"Copying files ({m[1]} of {m[2]})")
                    elif m[0] == "ok":
                        state["page"] = 4; show(); return
                    else:
                        messagebox.showerror(f"{APP} Setup", f"Setup could not finish:\n\n{m[1]}")
                        state["page"] = 2; show(); return
            except queue.Empty:
                pass
            root.after(80, poll)
        poll()

    def page_done():
        title(f"{APP} is installed", f"{CREDIT}.")
        tk.Label(body, bg=BG, fg=INK, font=("Segoe UI", 10), justify="left", anchor="w", wraplength=530,
                 text=("Open Jarvis, paste your Gemini API key when it asks, and say hello.\n\n"
                       "To remove it later, use Settings > Apps > Installed apps.")).pack(fill="x")
        ttk.Checkbutton(body, text=f"Start {APP} now", variable=state["launch"]).pack(anchor="w", pady=14)
        back.pack_forget(); nxt.state(["!disabled"]); nxt.configure(text="Finish")

    pages = [page_welcome, page_license, page_options, page_install, page_done]

    def show():
        clear(); pages[state["page"]]()

    def go_next():
        p = state["page"]
        if p == 2:
            problem = check_destination(Path(state["dir"].get()))
            if problem:
                messagebox.showwarning(f"{APP} Setup", problem); return
        if p == 4:
            if state["launch"].get():
                launch(Path(state["dir"].get()), wake=state["wake"].get())
            root.destroy(); return
        state["page"] = p + 1; show()

    def go_back():
        state["page"] = max(0, state["page"] - 1); show()

    nxt.configure(command=go_next); back.configure(command=go_back)
    show()
    root.mainloop()
    return 0


if __name__ == "__main__":
    args = sys.argv[1:]
    if any(a.upper() in ("/S", "--SILENT") for a in args):
        sys.exit(silent(args))
    sys.exit(wizard())
