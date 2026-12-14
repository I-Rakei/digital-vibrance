"""A dropdown with a rounded list, like the select in shadcn/ui.

Tk's own combobox opens its list in a separate window with square corners that cannot be
changed, so this one draws the list inside the app window.
"""

from tkinter import ttk


class Dropdown(ttk.Button):
    def __init__(self, parent, choices, command):
        super().__init__(parent, style="Select.TButton", command=self.toggle)
        self.command = command
        self.chosen = ""

        self.list = ttk.Frame(parent, style="Popover.TFrame", padding=4)
        self.rows = {}
        for choice in choices:
            row = ttk.Button(self.list, text=choice, style="Item.TButton")
            row.configure(command=lambda choice=choice: self.choose(choice))
            row.pack(fill="x")
            self.rows[choice] = row

        window = self.winfo_toplevel()
        window.bind("<Button-1>", self.close_on_outside_click, add="+")
        window.bind("<Escape>", lambda _: self.close(), add="+")

    def get(self):
        return self.chosen

    def set(self, choice):
        """Shows a choice without running the command. An empty text shows nothing chosen."""
        self.chosen = choice
        self.configure(text=choice)
        for name, row in self.rows.items():
            row.state(["selected" if name == choice else "!selected"])

    def choose(self, choice):
        self.set(choice)
        self.close()
        self.command()

    def toggle(self):
        if self.list.winfo_ismapped():
            self.close()
        else:
            self.list.place(in_=self, rely=1, y=4, relwidth=1)
            self.list.lift()

    def close(self):
        self.list.place_forget()

    def close_on_outside_click(self, event):
        inside_list = str(event.widget).startswith(str(self.list))
        if event.widget is not self and not inside_list:
            self.close()
