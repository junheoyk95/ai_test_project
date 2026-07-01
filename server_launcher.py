"""GUI launcher for the AI Fund Rcmd Assistant backend server.

Starts/stops the FastAPI/uvicorn server (with venv auto-setup) and shows
live logs in a window, with a button to open the app in a browser.
"""
import os
import subprocess
import sys
import threading
import tkinter as tk
import webbrowser
from tkinter import messagebox, scrolledtext

PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
BACKEND_DIR = os.path.join(PROJECT_ROOT, "backend")
VENV_DIR = os.path.join(BACKEND_DIR, ".venv")
VENV_PYTHON = os.path.join(VENV_DIR, "Scripts", "python.exe")
SERVER_URL = "http://127.0.0.1:8000"


class ServerLauncher(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("AI Fund Rcmd Assistant - Server Launcher")
        self.geometry("720x480")
        self.process = None

        top = tk.Frame(self)
        top.pack(fill="x", padx=10, pady=10)

        self.start_btn = tk.Button(top, text="서버 시작", width=14, command=self.start_server)
        self.start_btn.pack(side="left", padx=4)

        self.stop_btn = tk.Button(top, text="서버 중지", width=14, command=self.stop_server, state="disabled")
        self.stop_btn.pack(side="left", padx=4)

        self.open_btn = tk.Button(top, text="브라우저 열기", width=14, command=self.open_browser)
        self.open_btn.pack(side="left", padx=4)

        self.status_label = tk.Label(top, text="상태: 중지됨", fg="red")
        self.status_label.pack(side="left", padx=20)

        self.log_box = scrolledtext.ScrolledText(self, state="disabled", wrap="word", bg="black", fg="lightgreen")
        self.log_box.pack(fill="both", expand=True, padx=10, pady=(0, 10))

        self.protocol("WM_DELETE_WINDOW", self.on_close)

    def log(self, text):
        self.log_box.configure(state="normal")
        self.log_box.insert("end", text)
        self.log_box.see("end")
        self.log_box.configure(state="disabled")

    def set_status(self, text, color):
        self.status_label.configure(text=f"상태: {text}", fg=color)

    def start_server(self):
        if self.process is not None:
            return
        self.start_btn.configure(state="disabled")
        threading.Thread(target=self._setup_and_run, daemon=True).start()

    def _setup_and_run(self):
        try:
            if not os.path.exists(VENV_PYTHON):
                self.log("가상환경이 없어 새로 생성합니다...\n")
                self._run_and_stream([sys.executable, "-m", "venv", VENV_DIR], cwd=BACKEND_DIR)

            self.log("의존성 설치 확인 중...\n")
            self._run_and_stream(
                [VENV_PYTHON, "-m", "pip", "install", "-r", "requirements.txt", "-q"],
                cwd=BACKEND_DIR,
            )

            self.log(f"서버를 시작합니다: {SERVER_URL}\n")
            self.process = subprocess.Popen(
                [VENV_PYTHON, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", "8000"],
                cwd=BACKEND_DIR,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                bufsize=1,
            )
            self.after(0, lambda: self.set_status("실행 중", "green"))
            self.after(0, lambda: self.stop_btn.configure(state="normal"))

            for line in self.process.stdout:
                self.after(0, self.log, line)

            self.process.wait()
        except Exception as exc:
            self.after(0, self.log, f"오류 발생: {exc}\n")
        finally:
            self.process = None
            self.after(0, lambda: self.set_status("중지됨", "red"))
            self.after(0, lambda: self.start_btn.configure(state="normal"))
            self.after(0, lambda: self.stop_btn.configure(state="disabled"))

    def _run_and_stream(self, cmd, cwd):
        proc = subprocess.Popen(
            cmd, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1
        )
        for line in proc.stdout:
            self.after(0, self.log, line)
        proc.wait()

    def stop_server(self):
        if self.process is None:
            return
        self.log("서버를 중지합니다...\n")
        self.process.terminate()

    def open_browser(self):
        webbrowser.open(SERVER_URL)

    def on_close(self):
        if self.process is not None:
            if not messagebox.askyesno("종료", "서버가 실행 중입니다. 종료하시겠습니까?"):
                return
            self.process.terminate()
        self.destroy()


if __name__ == "__main__":
    app = ServerLauncher()
    app.mainloop()
