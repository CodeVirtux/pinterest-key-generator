import threading
import tkinter as tk
from tkinter import filedialog, messagebox

from pinterest_click_dropdown_keywords import extract_suggestions, validate_pin_id


class PinterestKeywordUI:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("Pinterest Pin Keyword Generator")
        self.root.geometry("1366x768")
        self.root.configure(bg="#d4d6db")

        container = tk.Frame(root, bg="#d4d6db", padx=24, pady=22)
        container.pack(fill="both", expand=True)

        title = tk.Label(
            container,
            text="Pinterest Keyword Generator",
            font=("Segoe UI", 19, "bold"),
            fg="#111827",
            bg="#d4d6db",
        )
        title.grid(row=0, column=0, sticky="w", pady=(0, 20))

        label = tk.Label(
            container,
            text="Pinterest Pin ID",
            font=("Segoe UI", 12),
            fg="#1f2937",
            bg="#d4d6db",
        )
        label.grid(row=1, column=0, sticky="w", pady=(0, 8))

        self.pin_entry = tk.Entry(
            container,
            font=("Segoe UI", 15),
            relief="solid",
            borderwidth=1,
        )
        self.pin_entry.grid(row=2, column=0, sticky="ew")
        self.pin_entry.insert(0, "56365432833953883")

        actions = tk.Frame(container, bg="#d4d6db")
        actions.grid(row=3, column=0, sticky="w", pady=(14, 18))

        self.generate_btn = tk.Button(
            actions,
            text="Generate Keywords",
            command=self.on_generate,
            font=("Segoe UI", 11, "bold"),
            fg="white",
            bg="#2563eb",
            activebackground="#1d4ed8",
            activeforeground="white",
            relief="flat",
            padx=18,
            pady=8,
        )
        self.generate_btn.pack(side="left")

        tk.Button(
            actions,
            text="Clear",
            command=self.clear_output,
            font=("Segoe UI", 11),
            relief="flat",
            padx=16,
            pady=8,
        ).pack(side="left", padx=(8, 0))

        tk.Button(
            actions,
            text="Copy Result",
            command=self.copy_output,
            font=("Segoe UI", 11),
            relief="flat",
            padx=12,
            pady=8,
        ).pack(side="left", padx=(8, 0))

        tk.Button(
            actions,
            text="Download",
            command=self.download_output,
            font=("Segoe UI", 11),
            relief="flat",
            padx=12,
            pady=8,
        ).pack(side="left", padx=(8, 0))

        result_label = tk.Label(
            container,
            text="Result",
            font=("Segoe UI", 12, "bold"),
            fg="#111827",
            bg="#d4d6db",
        )
        result_label.grid(row=4, column=0, sticky="w", pady=(0, 8))

        self.output = tk.Text(
            container,
            font=("Consolas", 13),
            wrap="word",
            relief="solid",
            borderwidth=1,
        )
        self.output.grid(row=5, column=0, sticky="nsew")

        container.columnconfigure(0, weight=1)
        container.rowconfigure(5, weight=1)

    def set_busy(self, busy: bool):
        self.generate_btn.config(state="disabled" if busy else "normal")

    def clear_output(self):
        self.output.delete("1.0", "end")

    def append_line(self, text: str):
        self.output.insert("end", text + "\n")
        self.output.see("end")

    def copy_output(self):
        content = self.output.get("1.0", "end").strip()
        if not content:
            return
        self.root.clipboard_clear()
        self.root.clipboard_append(content)
        messagebox.showinfo("Copied", "Result copied to clipboard.")

    def download_output(self):
        content = self.output.get("1.0", "end").strip()
        if not content:
            messagebox.showwarning("No Data", "No result to download.")
            return
        path = filedialog.asksaveasfilename(
            title="Save Keywords",
            defaultextension=".txt",
            filetypes=[("Text Files", "*.txt"), ("All Files", "*.*")],
            initialfile="pinterest_keywords.txt",
        )
        if not path:
            return
        with open(path, "w", encoding="utf-8") as f:
            f.write(content)
        messagebox.showinfo("Saved", "Keywords downloaded successfully.")

    def on_generate(self):
        pin_input = self.pin_entry.get().strip()
        try:
            pin_id = validate_pin_id(pin_input)
        except Exception as exc:
            messagebox.showerror("Input Error", str(exc))
            return

        self.clear_output()
        self.append_line(f"Generating keywords for pin: {pin_id} ...")
        self.set_busy(True)

        def work():
            try:
                keywords = extract_suggestions(pin_id)
                self.root.after(0, self.show_result, keywords)
            except Exception as exc:
                self.root.after(0, self.show_error, str(exc))

        threading.Thread(target=work, daemon=True).start()

    def show_result(self, keywords):
        self.set_busy(False)
        self.clear_output()
        if keywords:
            for item in keywords:
                self.append_line(item)
        else:
            self.append_line("No exact pin keywords found")

    def show_error(self, error_text: str):
        self.set_busy(False)
        self.clear_output()
        self.append_line("Request failed.")
        self.append_line(error_text)


def main():
    root = tk.Tk()
    PinterestKeywordUI(root)
    root.mainloop()


if __name__ == "__main__":
    main()
