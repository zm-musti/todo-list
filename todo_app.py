"""
todo_app.py
Einfache To-Do App mit Tkinter
Features:
 - Aufgaben hinzufügen / löschen
 - Priorität (Low/Medium/High)
 - Datum (optional: mit tkcalendar falls installiert)
 - Speichern / Laden (JSON)
 - Theme-Wechsel (Hell / Dunkel)
 - Filter nach Priorität
"""

import tkinter as tk
from tkinter import ttk, messagebox, simpledialog, filedialog
import json
from datetime import datetime

# Optional: tkcalendar für DateEntry nutzen (wenn installiert)
try:
    from tkcalendar import DateEntry
    CALENDAR_AVAILABLE = True
except Exception:
    CALENDAR_AVAILABLE = False

DATAFILE_DEFAULT = "tasks.json"

class TodoApp:
    def __init__(self, root):
        self.root = root
        root.title("Meine To-Do-Liste")
        root.geometry("700x450")
        root.minsize(600, 400)

        # Datenmodell: Liste von dicts: {"text":..., "priority":..., "date":..., "color":...}
        self.tasks = []

        # --- UI Aufbau ---
        top_frame = ttk.Frame(root, padding=(10,10))
        top_frame.pack(fill="x")

        # Eingabe für Aufgabe
        self.entry = ttk.Entry(top_frame)
        self.entry.pack(side="left", fill="x", expand=True, padx=(0,8))
        self.entry.bind("<Return>", lambda e: self.add_task())

        add_btn = ttk.Button(top_frame, text="Hinzufügen", command=self.add_task)
        add_btn.pack(side="left")

        # Priority Auswahl
        self.priority_var = tk.StringVar(value="Mittel")
        priority_box = ttk.Combobox(top_frame, textvariable=self.priority_var, values=["Niedrig","Mittel","Hoch"], width=8, state="readonly")
        priority_box.pack(side="left", padx=(8,0))

        # Datumsauswahl (falls tkcalendar installiert)
        if CALENDAR_AVAILABLE:
            self.date_entry = DateEntry(top_frame, width=12)
        else:
            self.date_entry = ttk.Entry(top_frame, width=12)
            self.date_entry.insert(0, "YYYY-MM-DD")
        self.date_entry.pack(side="left", padx=(8,0))

        # Middle: Listbox + Scrollbar
        mid_frame = ttk.Frame(root, padding=(10,0))
        mid_frame.pack(fill="both", expand=True)

        self.listbox = tk.Listbox(mid_frame, selectmode=tk.SINGLE)
        self.listbox.pack(side="left", fill="both", expand=True)
        self.listbox.bind("<Double-Button-1>", lambda e: self.edit_task())

        scrollbar = ttk.Scrollbar(mid_frame, orient="vertical", command=self.listbox.yview)
        scrollbar.pack(side="left", fill="y")
        self.listbox.config(yscrollcommand=scrollbar.set)

        # Right: Buttons
        right_frame = ttk.Frame(mid_frame, padding=(10,0))
        right_frame.pack(side="left", fill="y")

        del_btn = ttk.Button(right_frame, text="Löschen", command=self.delete_task)
        del_btn.pack(fill="x", pady=(0,6))

        color_btn = ttk.Button(right_frame, text="Farbe wechseln", command=self.change_color)
        color_btn.pack(fill="x", pady=(0,6))

        edit_btn = ttk.Button(right_frame, text="Bearbeiten", command=self.edit_task)
        edit_btn.pack(fill="x", pady=(0,6))

        save_btn = ttk.Button(right_frame, text="Speichern", command=self.save_tasks)
        save_btn.pack(fill="x", pady=(8,6))

        load_btn = ttk.Button(right_frame, text="Laden", command=self.load_tasks)
        load_btn.pack(fill="x", pady=(0,6))

        # Theme Wechsel
        theme_frame = ttk.Frame(root, padding=(10,6))
        theme_frame.pack(fill="x")

        ttk.Label(theme_frame, text="Theme:").pack(side="left")
        self.theme_var = tk.StringVar(value="Hell")
        theme_combo = ttk.Combobox(theme_frame, textvariable=self.theme_var, values=["Hell","Dunkel"], state="readonly", width=8)
        theme_combo.pack(side="left", padx=(6,10))
        theme_combo.bind("<<ComboboxSelected>>", lambda e: self.apply_theme())

        # Filter
        ttk.Label(theme_frame, text="Filter:").pack(side="left", padx=(6,0))
        self.filter_var = tk.StringVar(value="Alle")
        filter_combo = ttk.Combobox(theme_frame, textvariable=self.filter_var, values=["Alle","Hoch"], state="readonly", width=8)
        filter_combo.pack(side="left", padx=(6,0))
        filter_combo.bind("<<ComboboxSelected>>", lambda e: self.refresh_listbox())

        # Statuszeile
        self.status_var = tk.StringVar(value="Bereit")
        status = ttk.Label(root, textvariable=self.status_var, anchor="w")
        status.pack(fill="x", padx=8, pady=6)

        # Standard Theme anwenden
        self.current_theme = "Hell"
        self.apply_theme()
        # Try load default file
        try:
            self.load_tasks(DATAFILE_DEFAULT)
        except Exception:
            pass

    # --- Funktionalität ---
    def add_task(self):
        text = self.entry.get().strip()
        if not text:
            messagebox.showwarning("Leeres Feld", "Bitte gib eine Aufgabe ein.")
            return

        priority = self.priority_var.get()
        if CALENDAR_AVAILABLE:
            date = self.date_entry.get_date().strftime("%Y-%m-%d")
        else:
            date = self.date_entry.get().strip()
            # Validierung grob (keine strenge Prüfung)
            try:
                if date and date != "YYYY-MM-DD":
                    datetime.strptime(date, "%Y-%m-%d")
            except Exception:
                messagebox.showwarning("Datum ungültig", "Datum sollte im Format YYYY-MM-DD sein oder leer bleiben.")
                return

        task = {"text": text, "priority": priority, "date": date, "color": None}
        self.tasks.append(task)
        self.entry.delete(0, "end")
        self.refresh_listbox()
        self.status_var.set("Aufgabe hinzugefügt")

    def format_task_line(self, task, idx=None):
        # Anzeigeformat: [Prio] Text (Datum)
        pr = task.get("priority","")
        d = task.get("date","")
        text = task.get("text","")
        prefix = f"[{pr}] "
        suffix = f" ({d})" if d else ""
        return prefix + text + suffix

    def refresh_listbox(self):
        self.listbox.delete(0, "end")
        show = self.filter_var.get()
        for i, t in enumerate(self.tasks):
            if show == "Hoch" and t.get("priority") != "Hoch":
                continue
            self.listbox.insert("end", self.format_task_line(t, i))
            color = t.get("color")
            if color:
                try:
                    self.listbox.itemconfig("end", {"fg": color})
                except Exception:
                    pass

    def delete_task(self):
        sel = self.listbox.curselection()
        if not sel:
            messagebox.showinfo("Keine Auswahl", "Bitte wähle eine Aufgabe zum Löschen.")
            return
        index = sel[0]
        # Map index to tasks respecting filter
        index = self.index_in_tasks_from_listbox_index(index)
        if index is None:
            return
        del self.tasks[index]
        self.refresh_listbox()
        self.status_var.set("Aufgabe gelöscht")

    def index_in_tasks_from_listbox_index(self, listbox_idx):
        # Wenn kein Filter: index == listbox_idx
        if self.filter_var.get() == "Alle":
            return listbox_idx
        # Wenn gefiltert müssen wir die i-te sichtbare Aufgabe finden
        visible = []
        for i, t in enumerate(self.tasks):
            if self.filter_var.get() == "Hoch" and t.get("priority") == "Hoch":
                visible.append(i)
        if listbox_idx < len(visible):
            return visible[listbox_idx]
        return None

    def edit_task(self):
        sel = self.listbox.curselection()
        if not sel:
            messagebox.showinfo("Keine Auswahl", "Bitte wähle eine Aufgabe zum Bearbeiten.")
            return
        list_idx = sel[0]
        index = self.index_in_tasks_from_listbox_index(list_idx)
        if index is None:
            return
        task = self.tasks[index]
        # Einfache Dialoge zum Bearbeiten
        new_text = simpledialog.askstring("Bearbeiten", "Aufgabe:", initialvalue=task["text"])
        if new_text is None:  # Abgebrochen
            return
        new_prio = simpledialog.askstring("Priorität", "Priorität (Niedrig/Mittel/Hoch):", initialvalue=task.get("priority","Mittel"))
        if new_prio is None:
            return
        if CALENDAR_AVAILABLE:
            # DateEntry in neuem kleinen Fenster:
            win = tk.Toplevel(self.root)
            win.title("Datum wählen")
            de = DateEntry(win)
            de.pack(padx=10, pady=8)
            def ok():
                task["text"] = new_text.strip()
                task["priority"] = new_prio
                task["date"] = de.get_date().strftime("%Y-%m-%d")
                win.destroy()
                self.refresh_listbox()
            ttk.Button(win, text="OK", command=ok).pack(pady=(0,10))
        else:
            new_date = simpledialog.askstring("Datum", "Datum (YYYY-MM-DD) oder leer lassen:", initialvalue=task.get("date",""))
            if new_date is None:
                return
            task["text"] = new_text.strip()
            task["priority"] = new_prio
            task["date"] = new_date.strip()
            self.refresh_listbox()

    def change_color(self):
        # Einfacher Cycle von Farben zur Demonstration
        colors = [None, "red", "green", "blue", "orange", "purple"]
        sel = self.listbox.curselection()
        if not sel:
            messagebox.showinfo("Keine Auswahl", "Bitte wähle eine Aufgabe.")
            return
        list_idx = sel[0]
        index = self.index_in_tasks_from_listbox_index(list_idx)
        if index is None:
            return
        cur = self.tasks[index].get("color")
        try:
            nxt = colors[(colors.index(cur) + 1) % len(colors)]
        except ValueError:
            nxt = colors[1]
        self.tasks[index]["color"] = nxt
        self.refresh_listbox()

    def save_tasks(self, filename=None):
        if not filename:
            filename = filedialog.asksaveasfilename(defaultextension=".json", filetypes=[("JSON files","*.json")], initialfile=DATAFILE_DEFAULT)
            if not filename:
                return
        # Save tasks
        with open(filename, "w", encoding="utf-8") as f:
            json.dump(self.tasks, f, ensure_ascii=False, indent=2)
        self.status_var.set(f"Gespeichert: {filename}")

    def load_tasks(self, filename=None):
        if not filename:
            filename = filedialog.askopenfilename(defaultextension=".json", filetypes=[("JSON files","*.json")])
            if not filename:
                return
        with open(filename, "r", encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, list):
            self.tasks = data
        else:
            messagebox.showerror("Fehler", "Datei enthält keine gültige Aufgabenliste.")
            return
        self.refresh_listbox()
        self.status_var.set(f"Geladen: {filename}")

    def apply_theme(self):
        theme = self.theme_var.get()
        # Sehr einfache Theme-Änderung: Hintergründe und Listbox-Fg/Bg
        if theme == "Dunkel":
            self.root.configure(bg="#2b2b2b")
            style = ttk.Style()
            try:
                style.theme_use("clam")
            except Exception:
                pass
            style.configure(".", background="#2b2b2b", foreground="#f0f0f0")
            self.listbox.configure(bg="#1e1e1e", fg="#ffffff", selectbackground="#555555")
        else:
            self.root.configure(bg=None)
            style = ttk.Style()
            try:
                style.theme_use("default")
            except Exception:
                pass
            style.configure(".", background="#f0f0f0", foreground="#000000")
            self.listbox.configure(bg="white", fg="black", selectbackground="#cce6ff")
        self.refresh_listbox()

if __name__ == "__main__":
    root = tk.Tk()
    app = TodoApp(root)
    root.mainloop()
