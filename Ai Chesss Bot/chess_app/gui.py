from __future__ import annotations

import io
import time
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from typing import Optional

import chess
import chess.pgn

from chess_app.ai import ChessAI


UNICODE_PIECES = {
    # Use one glyph family for both colors so both sides have the same design.
    "P": "♟",
    "N": "♞",
    "B": "♝",
    "R": "♜",
    "Q": "♛",
    "K": "♚",
    "p": "♟",
    "n": "♞",
    "b": "♝",
    "r": "♜",
    "q": "♛",
    "k": "♚",
}


class ChessApp:
    BOARD_SIZE = 640
    TILE_SIZE = BOARD_SIZE // 8

    LIGHT_SQUARE = "#f3e6c8"
    DARK_SQUARE = "#bf8f68"
    HIGHLIGHT_SQUARE = "#e2c458"
    MOVE_HINT = "#3f88c5"
    DEFAULT_BASE_MINUTES = 10
    DEFAULT_INCREMENT_SECONDS = 0

    def __init__(self) -> None:
        self.root = tk.Tk()
        self.root.title("AI Chess Bot")
        self.root.geometry("1100x760")
        self.root.configure(bg="#1a1f26")

        self.board = chess.Board()
        self.ai = ChessAI(depth=3, use_opening_book=True)
        self.human_color = chess.WHITE
        self.ai_depth = 3

        self.selected_square: Optional[chess.Square] = None
        self.legal_targets: set[chess.Square] = set()
        self.timeout_winner: Optional[bool] = None

        self.status_var = tk.StringVar(value="Your move (White)")
        self.white_clock_var = tk.StringVar(value="White: 10:00")
        self.black_clock_var = tk.StringVar(value="Black: 10:00")

        self.depth_var = tk.StringVar(value="3")
        self.side_var = tk.StringVar(value="White")
        self.use_book_var = tk.BooleanVar(value=True)
        self.time_control_var = tk.StringVar(value="10+0")
        self.custom_minutes_var = tk.StringVar(value="10")
        self.custom_increment_var = tk.StringVar(value="0")

        self.base_seconds = float(self.DEFAULT_BASE_MINUTES * 60)
        self.increment_seconds = float(self.DEFAULT_INCREMENT_SECONDS)
        self.white_time = float(self.base_seconds)
        self.black_time = float(self.base_seconds)
        self.last_tick_time = time.monotonic()

        self._build_layout()
        self._draw_board()
        self._refresh_move_list()
        self._update_clocks()
        self._update_status()
        self._schedule_clock_tick()
        self._maybe_start_ai_turn()

    def _build_layout(self) -> None:
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("Panel.TFrame", background="#1a1f26")
        style.configure("Title.TLabel", background="#1a1f26", foreground="#f6f7f9", font=("Segoe UI", 20, "bold"))
        style.configure("Info.TLabel", background="#1a1f26", foreground="#dde3ec", font=("Segoe UI", 12))
        style.configure("SubTitle.TLabel", background="#1a1f26", foreground="#f6f7f9", font=("Segoe UI", 12, "bold"))
        style.configure("Clock.TLabel", background="#1a1f26", foreground="#f2c14e", font=("Consolas", 14, "bold"))
        style.configure("Action.TButton", font=("Segoe UI", 11, "bold"), padding=6)

        container = ttk.Frame(self.root, style="Panel.TFrame", padding=18)
        container.pack(fill=tk.BOTH, expand=True)

        left = ttk.Frame(container, style="Panel.TFrame")
        left.pack(side=tk.LEFT, fill=tk.BOTH, expand=False, padx=(0, 14))

        middle = ttk.Frame(container, style="Panel.TFrame")
        middle.pack(side=tk.LEFT, fill=tk.BOTH, expand=False)

        right = ttk.Frame(container, style="Panel.TFrame")
        right.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(18, 0))

        self.canvas = tk.Canvas(
            left,
            width=self.BOARD_SIZE,
            height=self.BOARD_SIZE,
            bg="#111418",
            highlightthickness=0,
        )
        self.canvas.pack()
        self.canvas.bind("<Button-1>", self._on_click)

        ttk.Label(middle, text="Move History", style="SubTitle.TLabel").pack(anchor=tk.W, pady=(8, 10))
        history_frame = ttk.Frame(middle, style="Panel.TFrame")
        history_frame.pack(fill=tk.Y, expand=True)

        self.move_list = tk.Listbox(
            history_frame,
            width=24,
            height=34,
            bg="#111418",
            fg="#e7edf5",
            selectbackground="#2d6ea8",
            font=("Consolas", 11),
            activestyle="none",
            highlightthickness=0,
            relief=tk.FLAT,
        )
        self.move_list.pack(side=tk.LEFT, fill=tk.Y, expand=False)

        scrollbar = ttk.Scrollbar(history_frame, orient=tk.VERTICAL, command=self.move_list.yview)
        scrollbar.pack(side=tk.LEFT, fill=tk.Y)
        self.move_list.configure(yscrollcommand=scrollbar.set)

        ttk.Label(right, text="AI Chess Bot", style="Title.TLabel").pack(anchor=tk.W, pady=(8, 10))

        ttk.Label(right, textvariable=self.white_clock_var, style="Clock.TLabel").pack(anchor=tk.W)
        ttk.Label(right, textvariable=self.black_clock_var, style="Clock.TLabel").pack(anchor=tk.W, pady=(0, 16))

        ttk.Label(
            right,
            textvariable=self.status_var,
            style="Info.TLabel",
            wraplength=210,
            justify=tk.LEFT,
        ).pack(anchor=tk.W, pady=(0, 20))

        ttk.Label(right, text="Difficulty", style="SubTitle.TLabel").pack(anchor=tk.W)
        depth_box = ttk.Combobox(right, state="readonly", textvariable=self.depth_var, values=["1", "2", "3", "4", "5"])
        depth_box.pack(anchor=tk.W, fill=tk.X, pady=(4, 10))

        ttk.Label(right, text="Play As", style="SubTitle.TLabel").pack(anchor=tk.W)
        side_box = ttk.Combobox(right, state="readonly", textvariable=self.side_var, values=["White", "Black"])
        side_box.pack(anchor=tk.W, fill=tk.X, pady=(4, 14))

        ttk.Label(right, text="Time Control", style="SubTitle.TLabel").pack(anchor=tk.W)
        tc_box = ttk.Combobox(
            right,
            state="readonly",
            textvariable=self.time_control_var,
            values=["3+0", "5+3", "10+0", "15+10", "Custom"],
        )
        tc_box.pack(anchor=tk.W, fill=tk.X, pady=(4, 8))
        tc_box.bind("<<ComboboxSelected>>", self._on_time_control_changed)

        custom_row = ttk.Frame(right, style="Panel.TFrame")
        custom_row.pack(anchor=tk.W, fill=tk.X, pady=(0, 12))
        ttk.Label(custom_row, text="Custom", style="Info.TLabel").pack(side=tk.LEFT)
        self.custom_minutes_entry = ttk.Entry(custom_row, width=5, textvariable=self.custom_minutes_var)
        self.custom_minutes_entry.pack(side=tk.LEFT, padx=(8, 4))
        ttk.Label(custom_row, text="min +", style="Info.TLabel").pack(side=tk.LEFT)
        self.custom_increment_entry = ttk.Entry(custom_row, width=5, textvariable=self.custom_increment_var)
        self.custom_increment_entry.pack(side=tk.LEFT, padx=(8, 4))
        ttk.Label(custom_row, text="sec", style="Info.TLabel").pack(side=tk.LEFT)

        ttk.Checkbutton(right, text="Use Opening Book", variable=self.use_book_var).pack(anchor=tk.W, pady=(0, 12))

        ttk.Button(right, text="New Game", command=self._new_game, style="Action.TButton").pack(
            anchor=tk.W, fill=tk.X, pady=(0, 8)
        )
        ttk.Button(right, text="Undo Move", command=self._undo_move, style="Action.TButton").pack(
            anchor=tk.W, fill=tk.X, pady=(0, 8)
        )
        ttk.Button(right, text="Save PGN", command=self._save_pgn, style="Action.TButton").pack(
            anchor=tk.W, fill=tk.X, pady=(0, 8)
        )
        ttk.Button(right, text="Load PGN", command=self._load_pgn, style="Action.TButton").pack(
            anchor=tk.W, fill=tk.X, pady=(0, 8)
        )

        help_text = (
            "How to play\n"
            "1. Click a piece to select it.\n"
            "2. Click a highlighted target square.\n"
            "3. AI responds automatically.\n"
            "4. Use New Game after changing settings."
        )
        ttk.Label(right, text=help_text, style="Info.TLabel", justify=tk.LEFT).pack(anchor=tk.W, pady=(20, 0))
        self._on_time_control_changed()

    def _new_game(self) -> None:
        self.ai_depth = int(self.depth_var.get())
        self.ai = ChessAI(depth=self.ai_depth, use_opening_book=self.use_book_var.get())
        self.human_color = chess.WHITE if self.side_var.get() == "White" else chess.BLACK
        self.base_seconds, self.increment_seconds = self._get_time_control_seconds()

        self.board.reset()
        self.selected_square = None
        self.legal_targets.clear()
        self.timeout_winner = None
        self.white_time = float(self.base_seconds)
        self.black_time = float(self.base_seconds)
        self.last_tick_time = time.monotonic()

        self._draw_board()
        self._refresh_move_list()
        self._update_clocks()
        self._update_status()
        self._maybe_start_ai_turn()

    def _undo_move(self) -> None:
        if self.timeout_winner is not None:
            return

        if len(self.board.move_stack) >= 2:
            self.board.pop()
            self.board.pop()
        elif len(self.board.move_stack) == 1:
            self.board.pop()
        self.selected_square = None
        self.legal_targets.clear()
        self._draw_board()
        self._refresh_move_list()
        self._update_status()
        self.last_tick_time = time.monotonic()

    def _on_click(self, event: tk.Event) -> None:
        if self._is_game_finished() or self.board.turn != self.human_color:
            return

        square = self._coords_to_square(event.x, event.y)
        if square is None:
            return

        piece = self.board.piece_at(square)

        if self.selected_square is None:
            if piece and piece.color == self.human_color:
                self.selected_square = square
                self.legal_targets = self._legal_targets_from(square)
                self._draw_board()
            return

        if square == self.selected_square:
            self.selected_square = None
            self.legal_targets.clear()
            self._draw_board()
            return

        move = self._find_move(self.selected_square, square)
        if move is not None:
            moving_color = self.board.turn
            self.board.push(move)
            self._apply_increment(moving_color)
            self.selected_square = None
            self.legal_targets.clear()
            self._draw_board()
            self._refresh_move_list()
            self._update_status()
            self.last_tick_time = time.monotonic()

            self.root.after(120, self._play_ai_move)
            return

        if piece and piece.color == self.human_color:
            self.selected_square = square
            self.legal_targets = self._legal_targets_from(square)
            self._draw_board()
            return

        self.selected_square = None
        self.legal_targets.clear()
        self._draw_board()

    def _play_ai_move(self) -> None:
        if self._is_game_finished() or self.board.turn == self.human_color:
            self._update_status()
            return

        self.status_var.set("AI is thinking...")
        self.root.update_idletasks()

        self.ai.use_opening_book = self.use_book_var.get()
        ai_move = self.ai.choose_move(self.board)
        if ai_move is not None:
            moving_color = self.board.turn
            self.board.push(ai_move)
            self._apply_increment(moving_color)

        self._draw_board()
        self._refresh_move_list()
        self._update_status()
        self.last_tick_time = time.monotonic()

    def _maybe_start_ai_turn(self) -> None:
        if not self._is_game_finished() and self.board.turn != self.human_color:
            self.root.after(120, self._play_ai_move)

    def _draw_board(self) -> None:
        self.canvas.delete("all")
        for display_rank in range(8):
            for display_file in range(8):
                board_file, board_rank = self._display_to_board_square(display_file, display_rank)
                square = chess.square(board_file, board_rank)

                x1 = display_file * self.TILE_SIZE
                y1 = display_rank * self.TILE_SIZE
                x2 = x1 + self.TILE_SIZE
                y2 = y1 + self.TILE_SIZE

                is_light = (display_file + display_rank) % 2 == 0
                color = self.LIGHT_SQUARE if is_light else self.DARK_SQUARE

                if self.selected_square == square:
                    color = self.HIGHLIGHT_SQUARE

                self.canvas.create_rectangle(x1, y1, x2, y2, fill=color, outline=color)

                if square in self.legal_targets:
                    self.canvas.create_oval(
                        x1 + self.TILE_SIZE * 0.38,
                        y1 + self.TILE_SIZE * 0.38,
                        x2 - self.TILE_SIZE * 0.38,
                        y2 - self.TILE_SIZE * 0.38,
                        fill=self.MOVE_HINT,
                        outline="",
                    )

                piece = self.board.piece_at(square)
                if piece:
                    symbol = UNICODE_PIECES.get(piece.symbol(), "")
                    text_color = "#f5f5f5" if piece.color == chess.WHITE else "#111111"
                    outline_color = "#111111" if piece.color == chess.WHITE else "#f5f5f5"
                    cx = x1 + self.TILE_SIZE // 2
                    cy = y1 + self.TILE_SIZE // 2
                    # Draw a tiny outline first so pieces stay visible on every square.
                    for ox, oy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                        self.canvas.create_text(
                            cx + ox,
                            cy + oy,
                            text=symbol,
                            font=("Segoe UI Symbol", 44),
                            fill=outline_color,
                        )
                    self.canvas.create_text(
                        cx,
                        cy,
                        text=symbol,
                        font=("Segoe UI Symbol", 44),
                        fill=text_color,
                    )

    def _display_to_board_square(self, display_file: int, display_rank: int) -> tuple[int, int]:
        if self.human_color == chess.WHITE:
            return display_file, 7 - display_rank
        return 7 - display_file, display_rank

    def _coords_to_square(self, x: int, y: int) -> Optional[chess.Square]:
        display_file = x // self.TILE_SIZE
        display_rank = y // self.TILE_SIZE
        if not (0 <= display_file < 8 and 0 <= display_rank < 8):
            return None

        board_file, board_rank = self._display_to_board_square(display_file, display_rank)
        return chess.square(board_file, board_rank)

    def _legal_targets_from(self, source: chess.Square) -> set[chess.Square]:
        targets: set[chess.Square] = set()
        for move in self.board.legal_moves:
            if move.from_square == source:
                targets.add(move.to_square)
        return targets

    def _find_move(self, source: chess.Square, target: chess.Square) -> Optional[chess.Move]:
        candidate = chess.Move(source, target)
        if candidate in self.board.legal_moves:
            return candidate

        # Promote to queen by default when pawn reaches final rank.
        promo = chess.Move(source, target, promotion=chess.QUEEN)
        if promo in self.board.legal_moves:
            return promo
        return None

    def _update_status(self) -> None:
        if self.timeout_winner is not None:
            winner_name = "White" if self.timeout_winner == chess.WHITE else "Black"
            self.status_var.set(f"Time over. {winner_name} wins.")
            return

        if self.board.is_checkmate():
            winner = "Black" if self.board.turn == chess.WHITE else "White"
            self.status_var.set(f"Checkmate. {winner} wins.")
            return
        if self.board.is_stalemate():
            self.status_var.set("Draw by stalemate.")
            return
        if self.board.is_insufficient_material():
            self.status_var.set("Draw by insufficient material.")
            return
        if self.board.can_claim_fifty_moves():
            self.status_var.set("Draw can be claimed (50-move rule).")
            return

        side = "White" if self.board.turn == chess.WHITE else "Black"
        check_text = " - Check" if self.board.is_check() else ""
        if self.board.turn == self.human_color:
            self.status_var.set(f"Your move ({side}){check_text} | Depth {self.ai_depth}")
        else:
            self.status_var.set(f"AI move ({side}){check_text} | Depth {self.ai_depth}")

    def _refresh_move_list(self) -> None:
        self.move_list.delete(0, tk.END)

        temp = chess.Board()
        rows: list[str] = []
        for index, move in enumerate(self.board.move_stack):
            san = temp.san(move)
            temp.push(move)

            if index % 2 == 0:
                rows.append(f"{(index // 2) + 1}. {san}")
            else:
                rows[-1] = f"{rows[-1]}   {san}"

        for row in rows:
            self.move_list.insert(tk.END, row)

        if rows:
            self.move_list.yview_moveto(1.0)

    def _save_pgn(self) -> None:
        file_path = filedialog.asksaveasfilename(
            title="Save PGN",
            defaultextension=".pgn",
            filetypes=[("PGN files", "*.pgn"), ("All files", "*.*")],
        )
        if not file_path:
            return

        game = chess.pgn.Game.from_board(self.board)
        game.headers["Event"] = "AI Chess Bot Game"
        game.headers["White"] = "Human" if self.human_color == chess.WHITE else "AI"
        game.headers["Black"] = "AI" if self.human_color == chess.WHITE else "Human"

        try:
            with open(file_path, "w", encoding="utf-8") as handle:
                print(game, file=handle, end="\n\n")
        except OSError as exc:
            messagebox.showerror("Save PGN", f"Could not save file:\n{exc}")
            return

        messagebox.showinfo("Save PGN", "Game saved successfully.")

    def _load_pgn(self) -> None:
        file_path = filedialog.askopenfilename(
            title="Load PGN",
            filetypes=[("PGN files", "*.pgn"), ("All files", "*.*")],
        )
        if not file_path:
            return

        try:
            with open(file_path, "r", encoding="utf-8") as handle:
                pgn_text = handle.read()
            game = chess.pgn.read_game(io.StringIO(pgn_text))
        except OSError as exc:
            messagebox.showerror("Load PGN", f"Could not open file:\n{exc}")
            return

        if game is None:
            messagebox.showerror("Load PGN", "Invalid PGN file.")
            return

        board = game.board()
        for move in game.mainline_moves():
            board.push(move)

        self.ai_depth = int(self.depth_var.get())
        self.ai = ChessAI(depth=self.ai_depth, use_opening_book=self.use_book_var.get())
        self.human_color = chess.WHITE if self.side_var.get() == "White" else chess.BLACK
        self.base_seconds, self.increment_seconds = self._get_time_control_seconds()

        self.board = board
        self.selected_square = None
        self.legal_targets.clear()
        self.timeout_winner = None
        self.white_time = float(self.base_seconds)
        self.black_time = float(self.base_seconds)
        self.last_tick_time = time.monotonic()

        self._draw_board()
        self._refresh_move_list()
        self._update_clocks()
        self._update_status()
        self._maybe_start_ai_turn()

    def _schedule_clock_tick(self) -> None:
        self.root.after(250, self._tick_clock)

    def _on_time_control_changed(self, _event: Optional[tk.Event] = None) -> None:
        is_custom = self.time_control_var.get() == "Custom"
        state = "normal" if is_custom else "disabled"
        self.custom_minutes_entry.configure(state=state)
        self.custom_increment_entry.configure(state=state)

    def _get_time_control_seconds(self) -> tuple[int, int]:
        if self.time_control_var.get() != "Custom":
            base_str, inc_str = self.time_control_var.get().split("+", maxsplit=1)
            return max(1, int(base_str)) * 60, max(0, int(inc_str))

        try:
            minutes = max(1, int(self.custom_minutes_var.get()))
            increment = max(0, int(self.custom_increment_var.get()))
        except ValueError:
            minutes = self.DEFAULT_BASE_MINUTES
            increment = self.DEFAULT_INCREMENT_SECONDS
            self.custom_minutes_var.set(str(minutes))
            self.custom_increment_var.set(str(increment))
            messagebox.showwarning("Time Control", "Invalid custom time. Using default 10+0.")

        return minutes * 60, increment

    def _apply_increment(self, color: bool) -> None:
        if self.increment_seconds <= 0:
            return
        if color == chess.WHITE:
            self.white_time += self.increment_seconds
        else:
            self.black_time += self.increment_seconds

    def _tick_clock(self) -> None:
        now = time.monotonic()
        elapsed = now - self.last_tick_time
        self.last_tick_time = now

        if not self._is_game_finished():
            if self.board.turn == chess.WHITE:
                self.white_time -= elapsed
                if self.white_time <= 0:
                    self.white_time = 0
                    self.timeout_winner = chess.BLACK
                    self.selected_square = None
                    self.legal_targets.clear()
                    self._draw_board()
            else:
                self.black_time -= elapsed
                if self.black_time <= 0:
                    self.black_time = 0
                    self.timeout_winner = chess.WHITE
                    self.selected_square = None
                    self.legal_targets.clear()
                    self._draw_board()

        self._update_clocks()
        self._update_status()
        self._schedule_clock_tick()

    def _is_game_finished(self) -> bool:
        return self.timeout_winner is not None or self.board.is_game_over()

    def _update_clocks(self) -> None:
        self.white_clock_var.set(f"White: {self._format_time(self.white_time)}")
        self.black_clock_var.set(f"Black: {self._format_time(self.black_time)}")

    def _format_time(self, seconds: float) -> str:
        safe_seconds = max(0, int(seconds))
        minutes = safe_seconds // 60
        rem = safe_seconds % 60
        return f"{minutes:02d}:{rem:02d}"

    def run(self) -> None:
        self.root.mainloop()
