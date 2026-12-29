"""Setup for Castle of the Winds: Redone v2.0: a checkbox and a picture for every option."""

import argparse
import json
import os
from pathlib import Path
from queue import Empty, Queue
import sys
from threading import Thread
import time
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from zipfile import BadZipFile

from compose import NEEDS, OPTIONS, THEMES, complete
from options import GROUPS, KEEP, OFF, TEXTS, THEME_TEXTS
import redone_install as core

PACKAGE = Path(__file__).resolve().with_name('redone-package')
DEFAULT = set(OPTIONS) - OFF
FOLDER = 'Castle of the Winds Redone'
PROMPT = 'Choose the original game to begin.'
DARK, GOLD = '#202936', '#ead1a8'


def next_folder(parent):
    candidate, number = parent / FOLDER, 2
    while candidate.exists():
        candidate, number = parent / f'{FOLDER} ({number})', number + 1
    return candidate


def friendly(error):
    if isinstance(error, BadZipFile):
        return 'That ZIP could not be opened. Choose a fresh copy of castl11a.zip.'
    if isinstance(error, FileExistsError):
        return str(error).rstrip('.') + '.'
    if isinstance(error, PermissionError):
        if 'in use' in str(error):
            return str(error).rstrip('.') + '.'
        return 'Windows could not save the files there. Try a folder under Documents.'
    if isinstance(error, ValueError):
        message = str(error).rstrip('.')
        if message.startswith(('Missing ', 'Unexpected or duplicate ')):
            return f'{message}. Choose the original castl11a.zip, or the folder with both games and their Help files.'
        return message + '.'
    if isinstance(error, OSError):
        return 'Setup could not read the game or write to the folder. Check the paths and the free disk space.'
    return 'Setup could not finish. Download it again and retry.'


class Window:
    def __init__(self, root, package=PACKAGE):
        self.root, self.package = root, package
        self.events, self.busy, self.done, self.error, self.before = Queue(), False, None, None, None
        self.photo, self.shown = None, None
        root.title('Castle of the Winds: Redone Setup')
        root.minsize(960, 640)
        root.columnconfigure(0, weight=1)
        root.rowconfigure(1, weight=1)
        root.protocol('WM_DELETE_WINDOW', self.close)
        if (package / 'redone.ico').is_file():
            root.iconbitmap(default=str(package / 'redone.ico'))
        root.option_add('*Font', ('Segoe UI', 10))
        style = ttk.Style(root)
        style.configure('Step.TLabel', font=('Segoe UI', 11, 'bold'))
        style.configure('Group.TLabel', font=('Segoe UI', 9, 'bold'), foreground='#7a5a1c')
        style.configure('Name.TLabel', font=('Segoe UI', 13, 'bold'))
        style.configure('Muted.TLabel', foreground='#4f5360')
        style.configure('Status.TLabel', foreground='#2f455d')
        style.configure('Error.TLabel', foreground='#9b2121')

        head = tk.Frame(root, background=DARK, padx=20, pady=9)
        head.grid(row=0, column=0, sticky='ew')
        tk.Label(head, text='Castle of the Winds I & II: Redone', font=('Segoe UI', 17, 'bold'),
                 foreground='#ffffff', background=DARK).pack(side='left')
        tk.Label(head, text=core.VERSION, font=('Segoe UI', 11), foreground=GOLD, background=DARK).pack(side='right')

        body = ttk.Frame(root, padding=(20, 10, 20, 6))
        body.grid(row=1, column=0, sticky='nsew')
        body.columnconfigure(1, weight=1)
        body.rowconfigure(3, weight=1)

        ttk.Label(body, text='1. Choose the game', style='Step.TLabel').grid(row=0, column=0, columnspan=2, sticky='w')
        line = ttk.Frame(body)
        line.grid(row=1, column=0, columnspan=2, sticky='ew', pady=(3, 8))
        line.columnconfigure(0, weight=1)
        self.source = tk.StringVar()
        entry = ttk.Entry(line, textvariable=self.source)
        entry.grid(row=0, column=0, sticky='ew')
        zipped = ttk.Button(line, text='Original ZIP…', command=self.choose_zip)
        zipped.grid(row=0, column=1, padx=(8, 0))
        folder = ttk.Button(line, text='Installed game or folder…', command=self.choose_folder)
        folder.grid(row=0, column=2, padx=(8, 0))

        ttk.Label(body, text='2. Choose what you want', style='Step.TLabel').grid(row=2, column=0, columnspan=2, sticky='w')
        left = ttk.Frame(body)
        left.grid(row=3, column=0, sticky='nw', pady=(2, 4))
        self.checks, self.boxes = {}, {}
        row = 0
        for title, names in GROUPS:
            ttk.Label(left, text=title.upper(), style='Group.TLabel').grid(row=row, column=0, sticky='w', pady=(5 if row else 0, 0))
            row += 1
            for name in names:
                value = self.checks[name] = tk.BooleanVar(value=name in DEFAULT)
                box = self.boxes[name] = ttk.Checkbutton(left, text=TEXTS[name][0], variable=value,
                                                         command=lambda name=name: self.toggled(name))
                box.grid(row=row, column=0, sticky='w', padx=(6, 24))
                for event in ('<Enter>', '<FocusIn>'):
                    box.bind(event, lambda _event, name=name: self.show(name))
                row += 1
        right = ttk.Frame(body)
        right.grid(row=3, column=1, sticky='nsew')
        right.columnconfigure(0, weight=1)
        self.picture = tk.Label(right, background='#11161d', borderwidth=1, relief='solid')
        self.picture.grid(row=0, column=0, sticky='w')
        self.name = ttk.Label(right, style='Name.TLabel')
        self.name.grid(row=1, column=0, sticky='w', pady=(6, 0))
        self.text = ttk.Label(right, wraplength=640, justify='left')
        self.text.grid(row=2, column=0, sticky='w', pady=(2, 0))
        right.bind('<Configure>', lambda event: self.text.configure(wraplength=max(300, event.width - 8)))
        buttons = ttk.Frame(body)
        buttons.grid(row=4, column=0, columnspan=2, sticky='w', pady=(0, 8))
        self.choices = [ttk.Button(buttons, text=text, command=lambda options=options: self.choose(options))
                        for text, options in (('Recommended', DEFAULT), ('Everything', set(OPTIONS)), ('Nothing', set()))]
        for button in self.choices:
            button.pack(side='left', padx=(0, 6))

        ttk.Label(buttons, text='WINDOW STYLE', style='Group.TLabel').pack(side='left', padx=(22, 4))
        self.theme = tk.StringVar(value='classic')
        self.themes = []
        for name in THEMES:
            button = ttk.Radiobutton(buttons, text=THEME_TEXTS[name][0], variable=self.theme, value=name,
                                     command=lambda name=name: self.show(name))
            button.pack(side='left', padx=(4, 6))
            for event in ('<Enter>', '<FocusIn>'):
                button.bind(event, lambda _event, name=name: self.show(name))
            self.themes.append(button)

        ttk.Label(body, text='3. Choose where to install', style='Step.TLabel').grid(row=5, column=0, columnspan=2, sticky='w')
        line = ttk.Frame(body)
        line.grid(row=6, column=0, columnspan=2, sticky='ew', pady=(3, 0))
        line.columnconfigure(0, weight=1)
        self.target = tk.StringVar(value=str(next_folder(Path.home() / 'Documents')))
        place = ttk.Entry(line, textvariable=self.target)
        place.grid(row=0, column=0, sticky='ew')
        change = ttk.Button(line, text='Change folder…', command=self.choose_target)
        change.grid(row=0, column=1, padx=(8, 0))
        self.place = (place, change)

        foot = ttk.Frame(root, padding=(20, 2, 20, 12))
        foot.grid(row=2, column=0, sticky='ew')
        foot.columnconfigure(0, weight=1)
        self.status = tk.StringVar(value=PROMPT)
        self.notice = ttk.Label(foot, textvariable=self.status, style='Status.TLabel', wraplength=640, justify='left')
        self.notice.grid(row=0, column=0, sticky='w')
        ttk.Button(foot, text='Credits and licenses', command=self.credits).grid(row=0, column=1, padx=(8, 0))
        ttk.Button(foot, text='Close', command=self.close).grid(row=0, column=2, padx=(8, 0))
        self.action = ttk.Button(foot, text='Install', command=self.begin)
        self.action.grid(row=0, column=3, padx=(8, 0))
        self.inputs = (entry, zipped, folder, *self.boxes.values(), *self.themes, *self.choices, *self.place)
        self.source.trace_add('write', lambda *_: self.refresh())
        self.target.trace_add('write', lambda *_: self.refresh())
        self.show(GROUPS[0][1][0])
        self.refresh()
        entry.focus_set()

    # choosing
    def options(self):
        return {name for name, value in self.checks.items() if value.get()}

    def choose(self, options):
        for name, value in self.checks.items():
            value.set(name in options)
        self.changed()

    def toggled(self, name):
        """An option brings what it needs, and takes along what needs it."""
        if self.checks[name].get():
            for other in complete({name}):
                self.checks[other].set(True)
        else:
            for other in OPTIONS:
                if name in complete({other}):
                    self.checks[other].set(False)
        self.show(name)
        self.changed()

    def changed(self):
        if self.done:                               # another round after an install
            self.done = None
            self.say(self.ready_text())
        self.refresh()

    def show(self, name):
        if self.shown == name:
            return
        self.shown = name
        title, text = (TEXTS[name][0], TEXTS[name][2]) if name in TEXTS else THEME_TEXTS[name]
        self.name.configure(text=title)
        self.text.configure(text=text)
        path = self.package / 'pictures' / f'{name}.png'
        try:
            self.photo = tk.PhotoImage(master=self.root, file=str(path))
            self.picture.configure(image=self.photo)
        except tk.TclError:
            self.photo = None
            self.picture.configure(image='')

    def folder(self):
        text = self.target.get().strip().strip('"')
        return Path(text).expanduser() if text else None

    def refresh(self):
        target = self.folder()
        self.action.configure(state='normal' if not self.busy and self.source.get().strip() and target else 'disabled')
        if not self.done:
            again = target and core.installed_choice(target)
            older = target and not again and core.older_install(target)
            self.action.configure(text='Apply changes' if again else 'Update' if older else 'Install', command=self.begin)

    def ready_text(self):
        target = self.folder() or '.'
        return ('Your saves and audio settings stay as they are.' if core.installed_choice(target) or core.older_install(target)
                else 'Both games are here. Choose what you want and click Install.')

    def say(self, text, error=False):
        self.notice.configure(style='Error.TLabel' if error else 'Status.TLabel')
        self.status.set(text)

    def choose_source(self, path):
        self.done = self.error = None
        self.source.set(str(path))
        try:
            found = core.installed_choice(path)
            if not found and core.older_install(path):
                self.source.set('')
                self.target.set(str(path))
                self.say('This is an older Redone. It will be updated here and your saves stay. Now choose the original ZIP (castl11a.zip).')
                self.refresh()
                return True
            core.read_originals(path)
        except (BadZipFile, OSError, RuntimeError, ValueError) as error:
            self.error = error
            self.source.set('')
            self.say(friendly(error), True)
            self.refresh()
            return False
        if found:
            self.target.set(str(path))
            self.choose(found[0])
            self.theme.set(found[1])
        self.say(self.ready_text())
        self.refresh()
        return True

    def choose_zip(self):
        if name := filedialog.askopenfilename(parent=self.root, title='Choose the original game (castl11a.zip)',
                                              filetypes=[('ZIP archives', '*.zip'), ('All files', '*')]):
            self.choose_source(Path(name))

    def choose_folder(self):
        if name := filedialog.askdirectory(parent=self.root, title='Choose an installed Redone or the original game folder'):
            self.choose_source(Path(name))

    def choose_target(self):
        if name := filedialog.askdirectory(parent=self.root, title='Choose where to install'):
            path = Path(name)
            self.target.set(str(path if core.installed_choice(path) or core.older_install(path) else next_folder(path)))

    # installing
    def lost(self, target, options):
        """Options with things in them that a hero in this folder may already have."""
        found = core.installed_choice(target)
        if not found:
            return []
        saves = [p for f in core.PARTS.values() for p in (target / f).glob('*.CWG')]
        return [TEXTS[name][0] for name in KEEP if name in found[0] and name not in options] if saves else []

    def begin(self):
        if self.busy:
            return
        source, target, options = Path(self.source.get().strip().strip('"')).expanduser(), self.folder(), complete(self.options())
        if lost := self.lost(target, options):
            if not messagebox.askokcancel(
                    'Saves in this folder', f'You have saves in this folder and are leaving out {", ".join(lost)}.\n\n'
                    'A hero who already has gear, spells or skills from these options may not work without them. '
                    'Keep them for that hero, or make a second install for a new one.\n\nContinue anyway?',
                    icon='warning', default='cancel', parent=self.root):
                return
        self.busy, self.error = True, None
        for widget in self.inputs:
            widget.configure(state='disabled')
        self.refresh()
        self.say('Starting…')
        Thread(target=self.work, args=(source, target, options, self.theme.get()), daemon=True).start()
        self.root.after(60, self.poll)

    def work(self, source, target, options, theme):
        try:
            core.install(source, target, options, theme, self.package, lambda text: self.events.put(('say', text)))
        except Exception as error:
            self.events.put(('error', error))
        else:
            self.events.put(('done', target))

    def poll(self):
        try:
            while True:
                kind, value = self.events.get_nowait()
                if kind == 'say':
                    self.say(value)
                    continue
                self.busy = False
                for widget in self.inputs:
                    widget.configure(state='normal')
                if kind == 'error':
                    self.error = value
                    self.say(friendly(value), True)
                    self.refresh()
                else:
                    self.done = value
                    self.source.set(str(value))
                    self.say('Ready. Start CASTLE1.EXE or CASTLE2.EXE in your Windows 3.1 or Win16 setup. '
                             'Run Setup again at any time to change your choice.')
                    self.action.configure(text='Open the folder', command=self.open, state='normal')
                return
        except Empty:
            self.root.after(60, self.poll)

    def open(self):
        try:
            os.startfile(self.done)
        except OSError:
            self.say(f'The games are in {self.done}')

    def credits(self):
        window = tk.Toplevel(self.root)
        window.title('Credits and licenses')
        window.geometry('640x420')
        window.transient(self.root)
        text = tk.Text(window, wrap='word', padx=12, pady=12)
        scroll = ttk.Scrollbar(window, command=text.yview)
        text.configure(yscrollcommand=scroll.set)
        scroll.pack(side='right', fill='y')
        text.pack(side='left', fill='both', expand=True)
        for path in [self.package / 'audio/AUDIOMOD/Audio Credits.txt', *sorted((self.package / 'Licenses').glob('*.txt'))]:
            text.insert('end', f'{path.stem}\n\n{path.read_text(encoding="utf-8", errors="replace")}\n\n')
        text.configure(state='disabled')
        window.bind('<Escape>', lambda _event: window.destroy())

    def close(self):
        if not self.busy:
            self.root.destroy()


def verify(args):
    """Work the window from a test, without showing it."""
    root = tk.Tk()
    root.withdraw()
    try:
        window = Window(root)
        assert str(window.action.cget('state')) == 'disabled'
        for name in (*OPTIONS, *THEMES):
            window.show(name)
            assert window.photo, f'no picture for {name}'
        window.target.set(args.destination)
        if not window.choose_source(Path(args.source)):
            raise window.error
        if args.options is not None:
            window.choose(set(args.options.split()))
        if args.theme:
            window.theme.set(args.theme)
        window.action.invoke()
        limit = time.monotonic() + 60
        while window.busy and time.monotonic() < limit:
            root.update()
            time.sleep(.02)
        if window.error:
            raise window.error
        assert window.done, 'Setup did not finish'
        report = {'success': True, 'options': sorted(core.installed_choice(args.destination)[0]), 'status': window.status.get()}
    except Exception as error:
        report = {'success': False, 'error': friendly(error), 'type': type(error).__name__, 'detail': str(error)}
    root.destroy()
    Path(args.verify).write_text(json.dumps(report), encoding='utf-8')
    return 0 if report['success'] else 1


def main():
    if len(sys.argv) > 1:
        parser = argparse.ArgumentParser()
        for name in ('verify', 'source', 'destination'):
            parser.add_argument('--' + name, required=True)
        parser.add_argument('--options')
        parser.add_argument('--theme', choices=THEMES)
        return verify(parser.parse_args())
    root = tk.Tk()
    root.withdraw()
    window = Window(root)
    here = Path(sys.executable).resolve().parent
    if getattr(sys, 'frozen', False) and core.installed_choice(here):
        window.choose_source(here)
    root.update_idletasks()
    root.deiconify()
    root.mainloop()
    return 0


if __name__ == '__main__':
    sys.exit(main())
