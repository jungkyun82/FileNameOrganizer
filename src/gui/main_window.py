"""tkinter GUI for batch-renaming files in a folder under user-defined rules."""
from __future__ import annotations

import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from src.file_ops import apply_rename_plan, list_files
from src.rename_rules import (
    RenamePlan,
    TemplateError,
    build_add_text_plan,
    build_replace_text_plan,
    build_template_plan,
    make_plan,
)


class MainWindow:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("FilenameOrganizer — 파일 이름 일괄 변경")
        self.root.geometry("980x680")

        self.folder: Path | None = None
        self.all_files: list[str] = []
        self.current_plan: RenamePlan | None = None

        self._build_ui()
        self._update_mode()

    # ---- UI construction ---------------------------------------------
    def _build_ui(self) -> None:
        top = ttk.Frame(self.root)
        top.pack(side=tk.TOP, fill=tk.X, padx=8, pady=6)
        ttk.Button(top, text="폴더 열기", command=self.open_folder).pack(side=tk.LEFT)
        self.folder_label = ttk.Label(top, text="폴더를 선택하세요.")
        self.folder_label.pack(side=tk.LEFT, padx=8)

        middle = ttk.Frame(self.root)
        middle.pack(side=tk.TOP, fill=tk.BOTH, expand=True, padx=8, pady=4)

        self._build_file_list_panel(middle)
        self._build_rule_panel(middle)
        self._build_preview_panel(self.root)
        self._build_bottom_bar(self.root)

    def _build_file_list_panel(self, parent: ttk.Frame) -> None:
        list_frame = ttk.LabelFrame(parent, text="파일 선택")
        list_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 6))

        btn_row = ttk.Frame(list_frame)
        btn_row.pack(side=tk.TOP, fill=tk.X, padx=4, pady=4)
        ttk.Button(btn_row, text="전체 선택", command=self.select_all).pack(side=tk.LEFT)
        ttk.Button(btn_row, text="전체 해제", command=self.select_none).pack(side=tk.LEFT, padx=4)

        list_container = ttk.Frame(list_frame)
        list_container.pack(side=tk.TOP, fill=tk.BOTH, expand=True, padx=4, pady=(0, 4))
        scrollbar = ttk.Scrollbar(list_container, orient=tk.VERTICAL)
        self.file_listbox = tk.Listbox(
            list_container, selectmode=tk.EXTENDED, yscrollcommand=scrollbar.set
        )
        scrollbar.config(command=self.file_listbox.yview)
        self.file_listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        # Ctrl+click already toggles individual items via tkinter's default
        # Listbox bindings (Windows/Linux). macOS conventionally uses
        # Command+click for the same thing, which tkinter has no built-in
        # binding for, so it's added explicitly here.
        self.file_listbox.bind("<Command-Button-1>", self._on_command_click)

    def _on_command_click(self, event: tk.Event) -> str:
        index = self.file_listbox.nearest(event.y)
        if self.file_listbox.selection_includes(index):
            self.file_listbox.selection_clear(index)
        else:
            self.file_listbox.selection_set(index)
        self.file_listbox.activate(index)
        self.file_listbox.selection_anchor(index)
        return "break"

    def _build_rule_panel(self, parent: ttk.Frame) -> None:
        rule_frame = ttk.LabelFrame(parent, text="이름 변경 규칙")
        rule_frame.pack(side=tk.LEFT, fill=tk.Y, padx=(6, 0))

        self.mode_var = tk.StringVar(value="template")
        for value, text in (
            ("template", "템플릿으로 전체 교체"),
            ("add", "문구 추가 (접두/접미)"),
            ("replace", "특정 문구 치환"),
        ):
            ttk.Radiobutton(
                rule_frame, text=text, variable=self.mode_var, value=value, command=self._update_mode
            ).pack(anchor="w", padx=6, pady=(6, 0))

        self.template_frame = ttk.Frame(rule_frame)
        ttk.Label(self.template_frame, text="템플릿:").pack(anchor="w")
        self.template_entry = ttk.Entry(self.template_frame, width=28)
        self.template_entry.insert(0, "{name}_{n:02d}")
        self.template_entry.pack(anchor="w", fill=tk.X)
        ttk.Label(self.template_frame, text="시작 순번:").pack(anchor="w", pady=(6, 0))
        self.start_index_entry = ttk.Entry(self.template_frame, width=10)
        self.start_index_entry.insert(0, "1")
        self.start_index_entry.pack(anchor="w")
        ttk.Label(
            self.template_frame,
            text="사용 가능: {n} 순번, {name} 원래 이름\n예: 사진_{n:03d}",
            foreground="#666666",
            justify=tk.LEFT,
        ).pack(anchor="w", pady=(6, 0))

        self.add_frame = ttk.Frame(rule_frame)
        ttk.Label(self.add_frame, text="추가할 문구:").pack(anchor="w")
        self.add_text_entry = ttk.Entry(self.add_frame, width=28)
        self.add_text_entry.pack(anchor="w", fill=tk.X)
        self.add_position_var = tk.StringVar(value="prefix")
        ttk.Radiobutton(
            self.add_frame, text="앞에 추가 (접두어)", variable=self.add_position_var, value="prefix"
        ).pack(anchor="w", pady=(6, 0))
        ttk.Radiobutton(
            self.add_frame, text="뒤에 추가 (접미어)", variable=self.add_position_var, value="suffix"
        ).pack(anchor="w")

        self.replace_frame = ttk.Frame(rule_frame)
        ttk.Label(self.replace_frame, text="찾을 문구:").pack(anchor="w")
        self.replace_find_entry = ttk.Entry(self.replace_frame, width=28)
        self.replace_find_entry.pack(anchor="w", fill=tk.X)
        ttk.Label(self.replace_frame, text="바꿀 문구:").pack(anchor="w", pady=(6, 0))
        self.replace_with_entry = ttk.Entry(self.replace_frame, width=28)
        self.replace_with_entry.pack(anchor="w", fill=tk.X)

        ttk.Button(rule_frame, text="미리보기", command=self.preview).pack(
            anchor="w", padx=6, pady=12
        )

    def _build_preview_panel(self, parent: tk.Tk) -> None:
        preview_frame = ttk.LabelFrame(parent, text="미리보기 (기존 이름 → 새 이름)")
        preview_frame.pack(side=tk.TOP, fill=tk.BOTH, expand=True, padx=8, pady=4)

        self.preview_tree = ttk.Treeview(
            preview_frame, columns=("old", "new"), show="headings"
        )
        self.preview_tree.heading("old", text="기존 이름")
        self.preview_tree.heading("new", text="새 이름")
        self.preview_tree.tag_configure("conflict", foreground="#cc0000")
        self.preview_tree.pack(side=tk.TOP, fill=tk.BOTH, expand=True, padx=4, pady=4)

    def _build_bottom_bar(self, parent: tk.Tk) -> None:
        bottom = ttk.Frame(parent)
        bottom.pack(side=tk.BOTTOM, fill=tk.X, padx=8, pady=6)
        self.status_var = tk.StringVar(value="폴더를 열어주세요.")
        ttk.Label(bottom, textvariable=self.status_var).pack(side=tk.LEFT)
        self.apply_button = ttk.Button(
            bottom, text="이름 변경 적용", command=self.apply, state=tk.DISABLED
        )
        self.apply_button.pack(side=tk.RIGHT)

    def _update_mode(self) -> None:
        for frame in (self.template_frame, self.add_frame, self.replace_frame):
            frame.pack_forget()
        mode = self.mode_var.get()
        target = {"template": self.template_frame, "add": self.add_frame, "replace": self.replace_frame}[mode]
        target.pack(fill=tk.X, padx=6, pady=4)

    # ---- Folder / file list --------------------------------------------
    def open_folder(self) -> None:
        directory = filedialog.askdirectory()
        if not directory:
            return
        self.folder = Path(directory)
        self.folder_label.config(text=str(self.folder))
        self._refresh_file_list()

    def _refresh_file_list(self) -> None:
        assert self.folder is not None
        self.all_files = list_files(str(self.folder))
        self.file_listbox.delete(0, tk.END)
        for name in self.all_files:
            self.file_listbox.insert(tk.END, name)
        self.status_var.set(f"{len(self.all_files)}개 파일. 파일을 선택하고 규칙을 설정하세요.")
        self.preview_tree.delete(*self.preview_tree.get_children())
        self.current_plan = None
        self.apply_button.config(state=tk.DISABLED)

    def select_all(self) -> None:
        self.file_listbox.select_set(0, tk.END)

    def select_none(self) -> None:
        self.file_listbox.select_clear(0, tk.END)

    # ---- Preview / apply ------------------------------------------------
    def _selected_names(self) -> list[str]:
        return [self.all_files[i] for i in self.file_listbox.curselection()]

    def preview(self) -> None:
        if self.folder is None:
            messagebox.showinfo("안내", "먼저 폴더를 열어주세요.")
            return
        selected_names = self._selected_names()
        if not selected_names:
            messagebox.showinfo("안내", "이름을 변경할 파일을 선택하세요.")
            return

        try:
            new_names = self._compute_new_names(selected_names)
        except TemplateError as exc:
            messagebox.showerror("템플릿 오류", str(exc))
            return
        except ValueError:
            messagebox.showerror("입력 오류", "시작 순번은 숫자로 입력하세요.")
            return

        existing = set(self.all_files)
        plan = make_plan(selected_names, new_names, existing)
        self.current_plan = plan

        self.preview_tree.delete(*self.preview_tree.get_children())
        conflict_set = set(plan.conflicts)
        for item in plan.items:
            tags = ("conflict",) if item.original_name in conflict_set else ()
            self.preview_tree.insert("", tk.END, values=(item.original_name, item.new_name), tags=tags)

        if plan.has_conflicts:
            self.status_var.set(f"이름 충돌 {len(plan.conflicts)}건 — 규칙을 수정한 뒤 다시 미리보기 하세요.")
            self.apply_button.config(state=tk.DISABLED)
        else:
            self.status_var.set(f"{len(plan.items)}개 파일 미리보기 완료. 적용하려면 버튼을 누르세요.")
            self.apply_button.config(state=tk.NORMAL)

    def _compute_new_names(self, selected_names: list[str]) -> list[str]:
        mode = self.mode_var.get()
        if mode == "template":
            template = self.template_entry.get()
            start_index = int(self.start_index_entry.get() or "1")
            return build_template_plan(selected_names, template, start_index)
        if mode == "add":
            text = self.add_text_entry.get()
            position = self.add_position_var.get()
            return build_add_text_plan(selected_names, text, position)
        find = self.replace_find_entry.get()
        replace = self.replace_with_entry.get()
        return build_replace_text_plan(selected_names, find, replace)

    def apply(self) -> None:
        if self.folder is None or self.current_plan is None or self.current_plan.has_conflicts:
            return
        count = len(self.current_plan.items)
        if not messagebox.askyesno("확인", f"{count}개 파일의 이름을 변경합니다. 계속할까요?"):
            return
        try:
            renamed = apply_rename_plan(str(self.folder), self.current_plan)
        except OSError as exc:
            messagebox.showerror("오류", f"이름 변경 중 오류가 발생했습니다: {exc}")
            return

        self.status_var.set(f"{len(renamed)}개 파일 이름 변경 완료.")
        self._refresh_file_list()


def run() -> None:
    root = tk.Tk()
    MainWindow(root)
    root.mainloop()
