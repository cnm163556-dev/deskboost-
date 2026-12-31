"""DeskBoost 图形界面（Tkinter，零额外 UI 依赖）."""

from __future__ import annotations

import os
import queue
import sys
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, font as tkfont, messagebox, ttk

from . import __version__
from .core import booster, cleaner, organizer, system_info
from .core.startup import StartupEntry, list_startup_items, toggle_startup
from .core.utils import human_size, is_windows, resource_path

BG = "#F1F5F9"
CARD = "#FFFFFF"
TEXT = "#0F172A"
MUTED = "#64748B"
ACCENT = "#2563EB"
ACCENT_DARK = "#1D4ED8"
ACCENT_SOFT = "#DBEAFE"
BORDER = "#E2E8F0"
GOOD = "#15803D"
DANGER = "#DC2626"
DANGER_DARK = "#B91C1C"


class DeskBoostApp(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("DeskBoost - 桌面三合一优化工具箱")
        self.geometry("1140x860")
        self.minsize(1020, 740)
        self.configure(bg=BG)
        if not is_windows():
            try:
                self.tk.call("tk", "scaling", 1.2)
            except tk.TclError:
                pass
        self.font_family = self._pick_font()
        self._setup_style()
        self._set_icon()

        self.targets = cleaner.default_targets()
        self._target_map = {target.key: target for target in self.targets}
        self._scan_results: dict[str, cleaner.ScanResult] = {}
        self._startup_map: dict[str, StartupEntry] = {}
        self._organize_plan: list[organizer.MovePlan] = []
        self._bg_queue: "queue.Queue" = queue.Queue()

        self._build_layout()
        self._poll_bg()
        self.refresh_system_info()
        self.after(150, self.refresh_startup)
        self.after(250, self.refresh_processes)

    # ------------------------------------------------------------------ 基础

    def _pick_font(self) -> str:
        families = set(tkfont.families(self))
        for candidate in (
            "Microsoft YaHei UI",
            "Microsoft YaHei",
            "PingFang SC",
            "Noto Sans CJK SC",
            "WenQuanYi Micro Hei",
            "Segoe UI",
        ):
            if candidate in families:
                return candidate
        return "TkDefaultFont"

    def _setup_style(self) -> None:
        ff = self.font_family
        self.option_add("*Font", (ff, 10))
        style = ttk.Style(self)
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        style.configure(".", font=(ff, 10), background=BG, foreground=TEXT)
        style.configure("TFrame", background=BG)
        style.configure("Card.TFrame", background=CARD)
        style.configure("Header.TFrame", background=BG)
        style.configure("TLabel", background=BG, foreground=TEXT)
        style.configure("Muted.TLabel", background=BG, foreground=MUTED)
        style.configure("Card.TLabel", background=CARD, foreground=TEXT)
        style.configure("CardMuted.TLabel", background=CARD, foreground=MUTED)
        style.configure("CardTitle.TLabel", background=CARD, foreground=TEXT, font=(ff, 12, "bold"))
        style.configure("Title.TLabel", background=BG, foreground=TEXT, font=(ff, 22, "bold"))
        style.configure("Sub.TLabel", background=BG, foreground=MUTED, font=(ff, 10))
        style.configure(
            "Badge.TLabel",
            background=ACCENT_SOFT,
            foreground=ACCENT_DARK,
            font=(ff, 9, "bold"),
            padding=(12, 6),
        )
        style.configure(
            "TButton",
            padding=(12, 7),
            background="#E2E8F0",
            foreground=TEXT,
            borderwidth=0,
            focusthickness=0,
            font=(ff, 10),
        )
        style.map("TButton", background=[("active", "#CBD5E1"), ("disabled", "#F1F5F9")], foreground=[("disabled", "#94A3B8")])
        style.configure("Accent.TButton", background=ACCENT, foreground="#FFFFFF", font=(ff, 10, "bold"))
        style.map("Accent.TButton", background=[("active", ACCENT_DARK), ("disabled", "#93C5FD")], foreground=[("disabled", "#FFFFFF")])
        style.configure("Danger.TButton", background="#FEE2E2", foreground=DANGER, font=(ff, 10, "bold"))
        style.map("Danger.TButton", background=[("active", "#FECACA"), ("disabled", "#F8FAFC")], foreground=[("disabled", "#FCA5A5")])
        style.configure(
            "Treeview",
            background=CARD,
            fieldbackground=CARD,
            foreground=TEXT,
            rowheight=30,
            font=(ff, 10),
            borderwidth=0,
            relief="flat",
        )
        style.map("Treeview", background=[("selected", ACCENT_SOFT)], foreground=[("selected", TEXT)])
        style.configure(
            "Treeview.Heading",
            background="#EEF2F7",
            foreground="#334155",
            font=(ff, 10, "bold"),
            relief="flat",
            padding=(6, 6),
        )
        style.map("Treeview.Heading", background=[("active", "#E2E8F0")])
        style.configure("TNotebook", background=BG, borderwidth=0, tabmargins=(0, 4, 0, 0))
        style.configure(
            "TNotebook.Tab",
            padding=(18, 9),
            background="#E2E8F0",
            foreground=MUTED,
            font=(ff, 10, "bold"),
            borderwidth=0,
        )
        style.map("TNotebook.Tab", background=[("selected", CARD)], foreground=[("selected", ACCENT_DARK)])
        style.configure("TEntry", padding=6, fieldbackground="#F8FAFC")
        style.configure("TScrollbar", background="#CBD5E1", troughcolor=CARD, borderwidth=0)

    def _set_icon(self) -> None:
        try:
            icon = resource_path("assets/icon.png")
            if os.path.exists(icon):
                self._icon_image = tk.PhotoImage(file=icon)
                self.iconphoto(True, self._icon_image)
        except Exception:
            pass

    # ------------------------------------------------------------------ 布局

    def _build_layout(self) -> None:
        container = ttk.Frame(self, padding=(24, 16, 24, 6))
        container.pack(fill="both", expand=True)

        header = ttk.Frame(container, style="Header.TFrame")
        header.pack(fill="x", pady=(0, 10))
        left = ttk.Frame(header, style="Header.TFrame")
        left.pack(side="left", fill="x", expand=True)
        ttk.Label(left, text="DeskBoost", style="Title.TLabel").pack(anchor="w")
        ttk.Label(
            left,
            text="开源桌面三合一优化工具箱 · 清理优化 / 桌面整理 / 性能加速",
            style="Sub.TLabel",
        ).pack(anchor="w", pady=(1, 0))
        badge = ttk.Label(header, text=f"v{__version__} · MIT License", style="Badge.TLabel")
        badge.pack(side="right", anchor="n")

        self.notebook = ttk.Notebook(container)
        self.notebook.pack(fill="both", expand=True)

        self.tab_clean = ttk.Frame(self.notebook, style="Card.TFrame", padding=(16, 14))
        self.tab_organize = ttk.Frame(self.notebook, style="Card.TFrame", padding=(16, 14))
        self.tab_boost = ttk.Frame(self.notebook, style="Card.TFrame", padding=(16, 14))
        self.notebook.add(self.tab_clean, text="清理优化")
        self.notebook.add(self.tab_organize, text="桌面整理")
        self.notebook.add(self.tab_boost, text="性能加速")

        self._build_clean_tab()
        self._build_organize_tab()
        self._build_boost_tab()

        footer = ttk.Frame(container, style="Header.TFrame")
        footer.pack(fill="x", pady=(6, 0))
        ttk.Label(
            footer,
            text="安全承诺：清理前先扫描并二次确认；文件整理可一键撤销；系统关键进程自动保护。",
            style="Muted.TLabel",
        ).pack(side="left")

    def _section_title(self, parent: tk.Widget, text: str) -> ttk.Frame:
        row = ttk.Frame(parent, style="Card.TFrame")
        row.pack(fill="x", pady=(0, 6))
        ttk.Label(row, text=text, style="CardTitle.TLabel").pack(side="left")
        return row

    def _separator(self, parent: tk.Widget) -> None:
        line = tk.Frame(parent, bg=BORDER, height=1)
        line.pack(fill="x", pady=(10, 10))

    def _make_tree(self, parent: tk.Widget, columns: list[tuple[str, str, int, str]], height: int) -> ttk.Treeview:
        wrapper = ttk.Frame(parent, style="Card.TFrame")
        wrapper.pack(fill="both", expand=True)
        tree = ttk.Treeview(
            wrapper,
            columns=[c[0] for c in columns],
            show="headings",
            height=height,
            selectmode="extended",
        )
        for key, heading, width, anchor in columns:
            tree.heading(key, text=heading, anchor=anchor)
            tree.column(key, width=width, minwidth=40, anchor=anchor, stretch=(key in {"path", "command", "dest", "name"}))
        scroll = ttk.Scrollbar(wrapper, orient="vertical", command=tree.yview)
        tree.configure(yscrollcommand=scroll.set)
        tree.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")
        tree.tag_configure("muted", foreground=MUTED)
        tree.tag_configure("protected", foreground="#94A3B8")
        return tree

    # ------------------------------------------------------------------ Tab 1 清理优化

    def _build_clean_tab(self) -> None:
        parent = self.tab_clean
        summary = ttk.Frame(parent, style="Card.TFrame")
        summary.pack(fill="x")
        for column in range(4):
            summary.columnconfigure(column, weight=1)

        def make_stat(column: int, title: str) -> tk.StringVar:
            cell = ttk.Frame(summary, style="Card.TFrame")
            cell.grid(row=0, column=column, sticky="w", padx=(0, 18))
            ttk.Label(cell, text=title, style="CardMuted.TLabel").pack(anchor="w")
            var = tk.StringVar(value="--")
            ttk.Label(cell, textvariable=var, style="Card.TLabel", font=(self.font_family, 12, "bold")).pack(anchor="w")
            return var

        self.sys_var = make_stat(0, "操作系统")
        self.cpu_var = make_stat(1, "CPU")
        self.mem_var = make_stat(2, "内存已用")
        self.disk_var = make_stat(3, "系统盘")

        self._separator(parent)

        row = self._section_title(parent, "垃圾清理")
        ttk.Button(row, text="一键清理", style="Accent.TButton", command=self.clean_all).pack(side="right", padx=(6, 0))
        ttk.Button(row, text="清理所选", command=self.clean_selected).pack(side="right", padx=(6, 0))
        self.scan_btn = ttk.Button(row, text="重新扫描", command=self.start_scan)
        self.scan_btn.pack(side="right")

        self.clean_tree = self._make_tree(
            parent,
            [
                ("label", "清理项", 150, "w"),
                ("size", "可释放", 100, "e"),
                ("files", "文件数", 80, "e"),
                ("path", "路径", 580, "w"),
            ],
            height=4,
        )

        self.clean_status = tk.StringVar(value="点击「重新扫描」统计可清理的缓存与临时文件，删除前会二次确认。")
        ttk.Label(parent, textvariable=self.clean_status, style="CardMuted.TLabel").pack(anchor="w", pady=(6, 0))

        self._separator(parent)

        row = self._section_title(parent, "开机启动项")
        ttk.Button(row, text="禁用 / 恢复所选", command=self.toggle_startup_selected).pack(side="right", padx=(6, 0))
        ttk.Button(row, text="刷新", command=self.refresh_startup).pack(side="right")

        self.startup_tree = self._make_tree(
            parent,
            [
                ("name", "名称", 180, "w"),
                ("source", "来源", 190, "w"),
                ("command", "启动命令", 490, "w"),
                ("state", "状态", 80, "center"),
            ],
            height=4,
        )
        self.startup_status = tk.StringVar(value="正在读取开机启动项…")
        ttk.Label(parent, textvariable=self.startup_status, style="CardMuted.TLabel").pack(anchor="w", pady=(6, 0))

    # ------------------------------------------------------------------ Tab 2 桌面整理

    def _build_organize_tab(self) -> None:
        parent = self.tab_organize
        row = self._section_title(parent, "桌面文件分类整理")
        ttk.Label(row, text="不会删除任何文件，可按撤销还原", style="CardMuted.TLabel").pack(side="right")

        path_row = ttk.Frame(parent, style="Card.TFrame")
        path_row.pack(fill="x", pady=(4, 0))
        default_folder = Path.home() / "Desktop"
        if not default_folder.is_dir():
            default_folder = Path.home()
        self.folder_var = tk.StringVar(value=str(default_folder))
        ttk.Label(path_row, text="整理文件夹", style="CardMuted.TLabel").pack(side="left")
        entry = ttk.Combobox(path_row, textvariable=self.folder_var, font=(self.font_family, 10))
        entry.pack(side="left", fill="x", expand=True, padx=10, ipady=1)
        ttk.Button(path_row, text="浏览…", command=self.choose_folder).pack(side="left")

        action_row = ttk.Frame(parent, style="Card.TFrame")
        action_row.pack(fill="x", pady=(10, 8))
        self.organize_preview_btn = ttk.Button(action_row, text="预览整理方案", command=self.preview_organize)
        self.organize_preview_btn.pack(side="left")
        self.organize_apply_btn = ttk.Button(action_row, text="开始整理", style="Accent.TButton", command=self.apply_organize)
        self.organize_apply_btn.pack(side="left", padx=(8, 0))
        self.organize_undo_btn = ttk.Button(action_row, text="撤销上次整理", command=self.undo_organize)
        self.organize_undo_btn.pack(side="left", padx=(8, 0))
        ttk.Label(
            action_row,
            text="按文件类型归入：文档 / 图片 / 视频 / 音频 / 压缩包 / 安装包 / 其他",
            style="CardMuted.TLabel",
        ).pack(side="right")

        self.organize_tree = self._make_tree(
            parent,
            [
                ("name", "文件名", 320, "w"),
                ("category", "分类", 110, "center"),
                ("dest", "移动后位置", 560, "w"),
            ],
            height=15,
        )
        self.organize_status = tk.StringVar(value="选择要整理的文件夹（默认桌面），先「预览整理方案」再开始整理。")
        ttk.Label(parent, textvariable=self.organize_status, style="CardMuted.TLabel").pack(anchor="w", pady=(6, 0))

    # ------------------------------------------------------------------ Tab 3 性能加速

    def _build_boost_tab(self) -> None:
        parent = self.tab_boost
        summary = ttk.Frame(parent, style="Card.TFrame")
        summary.pack(fill="x")
        for column in range(3):
            summary.columnconfigure(column, weight=1)

        def make_stat(column: int, title: str) -> tk.StringVar:
            cell = ttk.Frame(summary, style="Card.TFrame")
            cell.grid(row=0, column=column, sticky="w", padx=(0, 18))
            ttk.Label(cell, text=title, style="CardMuted.TLabel").pack(anchor="w")
            var = tk.StringVar(value="--")
            ttk.Label(cell, textvariable=var, style="Card.TLabel", font=(self.font_family, 12, "bold")).pack(anchor="w")
            return var

        self.boost_cpu_var = make_stat(0, "CPU 使用率")
        self.boost_mem_var = make_stat(1, "内存占用")
        self.power_var = make_stat(2, "当前电源模式（Windows / Linux 可切换）")

        self._separator(parent)

        row = self._section_title(parent, "后台进程（按内存占用排序）")
        ttk.Button(row, text="切换高性能", style="Accent.TButton", command=self.switch_high_performance).pack(side="right", padx=(6, 0))
        ttk.Button(row, text="释放内存", command=self.free_memory_click).pack(side="right", padx=(6, 0))
        ttk.Button(row, text="刷新", command=self.refresh_processes).pack(side="right")

        self.process_tree = self._make_tree(
            parent,
            [
                ("pid", "PID", 90, "e"),
                ("name", "进程名", 300, "w"),
                ("memory", "内存", 130, "e"),
                ("cpu", "CPU", 90, "e"),
                ("protected", "保护", 90, "center"),
            ],
            height=14,
        )

        bottom = ttk.Frame(parent, style="Card.TFrame")
        bottom.pack(fill="x", pady=(8, 0))
        ttk.Button(bottom, text="结束所选进程", style="Danger.TButton", command=self.kill_selected_processes).pack(side="left")
        self.process_status = tk.StringVar(value="系统关键进程（资源管理器、svchost、systemd 等）已锁定保护，无法被结束。")
        ttk.Label(bottom, textvariable=self.process_status, style="CardMuted.TLabel").pack(side="left", padx=(12, 0))

    # ------------------------------------------------------------------ 通用后台任务

    def _run_bg(self, work, done) -> None:
        """在后台线程执行耗时任务，结果通过队列回到主线程（Tkinter 不是线程安全的）。"""
        def runner() -> None:
            try:
                result = work()
            except Exception as exc:  # noqa: BLE001
                result = exc
            self._bg_queue.put(lambda: done(result))

        threading.Thread(target=runner, daemon=True).start()

    def _poll_bg(self) -> None:
        try:
            while True:
                callback = self._bg_queue.get_nowait()
                try:
                    callback()
                except Exception as exc:  # noqa: BLE001
                    messagebox.showerror("DeskBoost", f"操作失败: {exc}")
        except queue.Empty:
            pass
        self.after(80, self._poll_bg)

    # ------------------------------------------------------------------ 清理逻辑

    def refresh_system_info(self) -> None:
        try:
            report = system_info.collect_system_info()
        except Exception as exc:  # noqa: BLE001
            self.sys_var.set("读取失败")
            self.clean_status.set(f"系统信息读取失败: {exc}")
            return
        self.sys_var.set(f"{report.os_name} {report.release.split()[0] if report.release else ''}".strip())
        self.cpu_var.set(f"{report.cpu_count} 线程 · {report.cpu_percent:.0f}%")
        self.mem_var.set(f"{human_size(report.mem_used)} / {human_size(report.mem_total)}")
        disk = system_info.primary_disk(report)
        if disk:
            self.disk_var.set(f"已用 {disk.percent:.0f}% · 剩余 {human_size(disk.free)}")
        else:
            self.disk_var.set("未知")
        self.boost_cpu_var.set(f"{report.cpu_percent:.0f}%（{report.cpu_count} 线程）")
        self.boost_mem_var.set(f"{report.mem_percent:.0f}% · {human_size(report.mem_used)} / {human_size(report.mem_total)}")

    def start_scan(self) -> None:
        self.scan_btn.config(state="disabled")
        self.clean_status.set("正在扫描缓存和临时目录…")
        self._run_bg(lambda: [cleaner.scan_target(t) for t in self.targets], self._after_scan)

    def _after_scan(self, results) -> None:
        self.scan_btn.config(state="normal")
        if isinstance(results, Exception):
            messagebox.showerror("扫描失败", str(results))
            self.clean_status.set("扫描失败")
            return
        self.clean_tree.delete(*self.clean_tree.get_children())
        self._scan_results = {}
        total_bytes = 0
        total_files = 0
        for item in results:
            self._scan_results[item.target.key] = item
            total_bytes += item.total_bytes
            total_files += item.files
            status = "可清理" if item.total_bytes > 0 else ("空" if item.exists else "目录不存在")
            tag = () if item.total_bytes > 0 else ("muted",)
            self.clean_tree.insert(
                "",
                "end",
                iid=item.target.key,
                values=(item.target.label, item.size_text, item.files, item.target.path),
                tags=tag,
            )
        self.clean_status.set(
            f"扫描完成：发现 {human_size(total_bytes)} 可清理（{total_files} 个文件）。在上方选中要清理的项目，或点「一键清理」。"
        )

    def _selected_targets(self) -> list[cleaner.CleanTarget]:
        keys = [iid for iid in self.clean_tree.selection() if iid in self._target_map]
        return [self._target_map[key] for key in keys]

    def clean_selected(self) -> None:
        targets = self._selected_targets()
        if not targets:
            messagebox.showinfo("清理所选", "请先在列表中选中要清理的项目（可按住 Ctrl / Shift 多选）。")
            return
        self._confirm_and_clean(targets, label=f"选中的 {len(targets)} 项")

    def clean_all(self) -> None:
        targets = [t for t in self.targets if self._scan_results.get(t.key) and self._scan_results[t.key].total_bytes > 0]
        if not targets:
            if not self._scan_results:
                messagebox.showinfo("一键清理", "请先点「重新扫描」，扫描完成后再清理。")
                self.start_scan()
            else:
                messagebox.showinfo("一键清理", "当前没有可清理的项目。")
            return
        self._confirm_and_clean(targets, label="全部可清理项")

    def _confirm_and_clean(self, targets: list[cleaner.CleanTarget], label: str) -> None:
        total = sum(self._scan_results.get(t.key).total_bytes if self._scan_results.get(t.key) else 0 for t in targets)
        if not messagebox.askyesno(
            "确认清理",
            f"将清理【{label}】，约 {human_size(total)}。\n\n只会删除缓存 / 临时文件，正在使用或无权限的文件会自动跳过。是否继续？",
        ):
            return
        self.scan_btn.config(state="disabled")
        self.clean_status.set("正在清理，请稍候…")

        def work() -> list[cleaner.CleanResult]:
            return [cleaner.clean_target(target) for target in targets]

        def done(results) -> None:
            self.scan_btn.config(state="normal")
            if isinstance(results, Exception):
                messagebox.showerror("清理失败", str(results))
                self.clean_status.set("清理失败")
                return
            files = sum(r.stats.removed_files for r in results)
            size = sum(r.stats.removed_bytes for r in results)
            skipped = sum(r.stats.skipped for r in results)
            self.clean_status.set(f"已清理 {human_size(size)}（{files} 个文件），{skipped} 项被跳过。")
            msg = f"清理完成：释放 {human_size(size)}，删除 {files} 个文件。"
            if skipped:
                msg += f"\n{skipped} 个正在使用 / 无权限的项目已自动跳过。"
            messagebox.showinfo("清理完成", msg)
            self.start_scan()

        self._run_bg(work, done)

    # ------------------------------------------------------------------ 启动项逻辑

    def refresh_startup(self) -> None:
        try:
            entries = list_startup_items()
        except Exception as exc:  # noqa: BLE001
            self.startup_status.set(f"读取启动项失败: {exc}")
            return
        self.startup_tree.delete(*self.startup_tree.get_children())
        self._startup_map = {}
        for index, entry in enumerate(entries):
            iid = f"startup-{index}"
            self._startup_map[iid] = entry
            state = "启用" if entry.enabled else "已禁用"
            tags = () if entry.enabled else ("muted",)
            self.startup_tree.insert("", "end", iid=iid, values=(entry.name, entry.source, entry.command, state), tags=tags)
        self.startup_status.set(
            f"共 {len(entries)} 个启动项。禁用时会先备份，可随时恢复；系统级项目需要管理员权限时只读显示。"
        )

    def toggle_startup_selected(self) -> None:
        selected = [self._startup_map[iid] for iid in self.startup_tree.selection() if iid in self._startup_map]
        if not selected:
            messagebox.showinfo("开机启动项", "请先选中一个或多个启动项。")
            return
        actionable = [entry for entry in selected if entry.can_toggle]
        if not actionable:
            messagebox.showinfo("开机启动项", "所选项目为系统级启动项，需要管理员权限，DeskBoost 不会擅自修改。")
            return
        lines = []
        for entry in actionable:
            action = "恢复" if not entry.enabled else "禁用"
            lines.append(f"· {action}：{entry.name}")
        if not messagebox.askyesno("确认修改启动项", "\n".join(lines) + "\n\n继续吗？"):
            return
        messages = []
        for entry in actionable:
            ok, msg = toggle_startup(entry, enable=not entry.enabled)
            messages.append(msg)
        messagebox.showinfo("开机启动项", "\n".join(messages))
        self.refresh_startup()

    # ------------------------------------------------------------------ 整理逻辑

    def choose_folder(self) -> None:
        folder = filedialog.askdirectory(initialdir=self.folder_var.get() or str(Path.home()))
        if folder:
            self.folder_var.set(folder)
            self.organize_tree.delete(*self.organize_tree.get_children())
            self._organize_plan = []
            self.organize_status.set("已切换文件夹，请点击「预览整理方案」。")

    def preview_organize(self) -> None:
        folder = self.folder_var.get().strip()
        try:
            plans = organizer.plan_organize(folder)
        except Exception as exc:  # noqa: BLE001
            messagebox.showerror("无法预览", str(exc))
            return
        self._organize_plan = plans
        self.organize_tree.delete(*self.organize_tree.get_children())
        for index, plan in enumerate(plans):
            self.organize_tree.insert("", "end", iid=f"plan-{index}", values=(plan.filename, plan.category, plan.destination))
        summary = organizer.plan_summary(plans)
        if not plans:
            self.organize_status.set("这个文件夹里没有需要整理的散落文件（文件夹、隐藏文件不会动）。")
        else:
            detail = "、".join(f"{name} {count}" for name, count in summary.items())
            self.organize_status.set(f"共 {len(plans)} 个文件待整理：{detail}。确认无误后点击「开始整理」。")

    def apply_organize(self) -> None:
        folder = self.folder_var.get().strip()
        try:
            plans = organizer.plan_organize(folder)
        except Exception as exc:  # noqa: BLE001
            messagebox.showerror("无法整理", str(exc))
            return
        if not plans:
            messagebox.showinfo("开始整理", "没有需要整理的文件。")
            return
        if not messagebox.askyesno(
            "确认整理",
            f"将把 {len(plans)} 个文件移动到分类文件夹（不会删除文件）。\n整理后可用「撤销上次整理」还原。继续吗？",
        ):
            return
        result = organizer.apply_plan(plans, folder)
        msg = f"已移动 {result.moved} 个文件到分类文件夹。"
        if result.errors:
            msg += "\n未成功：" + "；".join(result.errors[:5])
        messagebox.showinfo("整理完成", msg)
        self.preview_organize()
        self.organize_status.set(msg)

    def undo_organize(self) -> None:
        result = organizer.undo_last()
        if result.restored == 0 and result.errors:
            messagebox.showinfo("撤销整理", "\n".join(result.errors[:5]))
            return
        msg = f"已恢复 {result.restored} 个文件到原位。"
        if result.errors:
            msg += "\n部分未恢复：" + "；".join(result.errors[:5])
        messagebox.showinfo("撤销整理", msg)
        self.organize_status.set(msg)
        self.preview_organize()
        self.organize_status.set(msg)

    # ------------------------------------------------------------------ 加速逻辑

    def refresh_processes(self) -> None:
        self.refresh_system_info()
        try:
            self.power_var.set(booster.power_status())
        except Exception:
            self.power_var.set("未知")
        try:
            processes = booster.top_processes(limit=40)
        except Exception as exc:  # noqa: BLE001
            self.process_status.set(f"读取进程失败: {exc}")
            return
        self.process_tree.delete(*self.process_tree.get_children())
        for proc in processes:
            tag = ("protected",) if proc.protected else ()
            self.process_tree.insert(
                "",
                "end",
                iid=f"proc-{proc.pid}",
                values=(proc.pid, proc.name, f"{proc.memory_mb:.1f} MB", f"{proc.cpu_percent:.0f}%", "已保护" if proc.protected else ""),
                tags=tag,
            )
        self.process_status.set(f"已显示内存占用最高的 {len(processes)} 个进程；系统关键进程已锁定保护。")

    def kill_selected_processes(self) -> None:
        selected = self.process_tree.selection()
        if not selected:
            messagebox.showinfo("结束进程", "请先在列表中选中要结束的进程。")
            return
        targets = []
        for iid in selected:
            values = self.process_tree.item(iid, "values")
            if not values:
                continue
            pid = int(values[0])
            name = values[1]
            if "protected" in self.process_tree.item(iid, "tags"):
                continue
            targets.append((pid, name))
        if not targets:
            messagebox.showinfo("结束进程", "所选进程均为系统关键进程，已保护，不能结束。")
            return
        lines = "\n".join(f"· {name} (PID {pid})" for pid, name in targets)
        if not messagebox.askyesno("确认结束进程", f"将强制结束以下进程，未保存的数据可能丢失：\n{lines}\n\n继续吗？"):
            return
        messages = []
        for pid, _ in targets:
            _, msg = booster.end_process(pid)
            messages.append(msg)
        messagebox.showinfo("结束进程", "\n".join(messages))
        self.refresh_processes()

    def free_memory_click(self) -> None:
        ok, msg = booster.trim_memory()
        messagebox.showinfo("释放内存", msg)
        self.refresh_system_info()

    def switch_high_performance(self) -> None:
        ok, msg = booster.set_high_performance()
        messagebox.showinfo("电源模式", msg)
        try:
            self.power_var.set(booster.power_status())
        except Exception:
            pass


def run() -> None:
    if is_windows():
        try:
            import ctypes

            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except Exception:
            pass
    app = DeskBoostApp()
    app.mainloop()


if __name__ == "__main__":
    run()
