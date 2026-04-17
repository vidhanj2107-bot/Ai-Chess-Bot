from __future__ import annotations

import random
from dataclasses import dataclass
from typing import Optional

import chess


PIECE_VALUES = {
    chess.PAWN: 100,
    chess.KNIGHT: 320,
    chess.BISHOP: 330,
    chess.ROOK: 500,
    chess.QUEEN: 900,
    chess.KING: 0,
}


PAWN_TABLE = [
    0, 0, 0, 0, 0, 0, 0, 0,
    50, 50, 50, 50, 50, 50, 50, 50,
    10, 10, 20, 30, 30, 20, 10, 10,
    5, 5, 10, 25, 25, 10, 5, 5,
    0, 0, 0, 20, 20, 0, 0, 0,
    5, -5, -10, 0, 0, -10, -5, 5,
    5, 10, 10, -20, -20, 10, 10, 5,
    0, 0, 0, 0, 0, 0, 0, 0,
]

KNIGHT_TABLE = [
    -50, -40, -30, -30, -30, -30, -40, -50,
    -40, -20, 0, 0, 0, 0, -20, -40,
    -30, 0, 10, 15, 15, 10, 0, -30,
    -30, 5, 15, 20, 20, 15, 5, -30,
    -30, 0, 15, 20, 20, 15, 0, -30,
    -30, 5, 10, 15, 15, 10, 5, -30,
    -40, -20, 0, 5, 5, 0, -20, -40,
    -50, -40, -30, -30, -30, -30, -40, -50,
]

BISHOP_TABLE = [
    -20, -10, -10, -10, -10, -10, -10, -20,
    -10, 0, 0, 0, 0, 0, 0, -10,
    -10, 0, 5, 10, 10, 5, 0, -10,
    -10, 5, 5, 10, 10, 5, 5, -10,
    -10, 0, 10, 10, 10, 10, 0, -10,
    -10, 10, 10, 10, 10, 10, 10, -10,
    -10, 5, 0, 0, 0, 0, 5, -10,
    -20, -10, -10, -10, -10, -10, -10, -20,
]

ROOK_TABLE = [
    0, 0, 0, 0, 0, 0, 0, 0,
    5, 10, 10, 10, 10, 10, 10, 5,
    -5, 0, 0, 0, 0, 0, 0, -5,
    -5, 0, 0, 0, 0, 0, 0, -5,
    -5, 0, 0, 0, 0, 0, 0, -5,
    -5, 0, 0, 0, 0, 0, 0, -5,
    -5, 0, 0, 0, 0, 0, 0, -5,
    0, 0, 0, 5, 5, 0, 0, 0,
]

QUEEN_TABLE = [
    -20, -10, -10, -5, -5, -10, -10, -20,
    -10, 0, 0, 0, 0, 0, 0, -10,
    -10, 0, 5, 5, 5, 5, 0, -10,
    -5, 0, 5, 5, 5, 5, 0, -5,
    0, 0, 5, 5, 5, 5, 0, -5,
    -10, 5, 5, 5, 5, 5, 0, -10,
    -10, 0, 5, 0, 0, 0, 0, -10,
    -20, -10, -10, -5, -5, -10, -10, -20,
]

KING_MIDGAME_TABLE = [
    -30, -40, -40, -50, -50, -40, -40, -30,
    -30, -40, -40, -50, -50, -40, -40, -30,
    -30, -40, -40, -50, -50, -40, -40, -30,
    -30, -40, -40, -50, -50, -40, -40, -30,
    -20, -30, -30, -40, -40, -30, -30, -20,
    -10, -20, -20, -20, -20, -20, -20, -10,
    20, 20, 0, 0, 0, 0, 20, 20,
    20, 30, 10, 0, 0, 10, 30, 20,
]

PIECE_SQUARE_TABLES = {
    chess.PAWN: PAWN_TABLE,
    chess.KNIGHT: KNIGHT_TABLE,
    chess.BISHOP: BISHOP_TABLE,
    chess.ROOK: ROOK_TABLE,
    chess.QUEEN: QUEEN_TABLE,
    chess.KING: KING_MIDGAME_TABLE,
}


OPENING_BOOK_LINES = [
    ["e4", "e5", "Nf3", "Nc6", "Bb5", "a6", "Ba4", "Nf6"],
    ["e4", "e5", "Nf3", "Nc6", "Bc4", "Bc5", "c3", "Nf6"],
    ["e4", "c5", "Nf3", "d6", "d4", "cxd4", "Nxd4", "Nf6"],
    ["d4", "d5", "c4", "e6", "Nc3", "Nf6", "Bg5", "Be7"],
    ["d4", "Nf6", "c4", "g6", "Nc3", "Bg7", "e4", "d6"],
    ["c4", "e5", "Nc3", "Nf6", "Nf3", "Nc6", "g3", "d5"],
]


@dataclass
class SearchResult:
    score: int
    move: Optional[chess.Move]


class ChessAI:
    def __init__(self, depth: int = 3, use_opening_book: bool = True) -> None:
        self.depth = max(1, depth)
        self.use_opening_book = use_opening_book

    def choose_move(self, board: chess.Board) -> Optional[chess.Move]:
        if board.is_game_over():
            return None

        if self.use_opening_book:
            book_move = self._opening_book_move(board)
            if book_move is not None:
                return book_move

        result = self._minimax(board, self.depth, -10_000_000, 10_000_000, board.turn)
        return result.move

    def _opening_book_move(self, board: chess.Board) -> Optional[chess.Move]:
        temp = chess.Board()
        played_san: list[str] = []
        for move in board.move_stack:
            played_san.append(temp.san(move))
            temp.push(move)

        candidates: list[chess.Move] = []
        for line in OPENING_BOOK_LINES:
            if len(played_san) >= len(line):
                continue
            if line[: len(played_san)] != played_san:
                continue

            try:
                candidate_move = board.parse_san(line[len(played_san)])
            except ValueError:
                continue

            if candidate_move in board.legal_moves:
                candidates.append(candidate_move)

        if not candidates:
            return None
        return random.choice(candidates)

    def _minimax(
        self,
        board: chess.Board,
        depth: int,
        alpha: int,
        beta: int,
        maximizing_color: bool,
    ) -> SearchResult:
        if depth == 0 or board.is_game_over():
            return SearchResult(score=self._evaluate(board, maximizing_color), move=None)

        best_move: Optional[chess.Move] = None

        if board.turn == maximizing_color:
            max_eval = -10_000_000
            for move in self._ordered_moves(board):
                board.push(move)
                eval_result = self._minimax(board, depth - 1, alpha, beta, maximizing_color)
                board.pop()

                if eval_result.score > max_eval:
                    max_eval = eval_result.score
                    best_move = move

                alpha = max(alpha, eval_result.score)
                if beta <= alpha:
                    break
            return SearchResult(score=max_eval, move=best_move)

        min_eval = 10_000_000
        for move in self._ordered_moves(board):
            board.push(move)
            eval_result = self._minimax(board, depth - 1, alpha, beta, maximizing_color)
            board.pop()

            if eval_result.score < min_eval:
                min_eval = eval_result.score
                best_move = move

            beta = min(beta, eval_result.score)
            if beta <= alpha:
                break
        return SearchResult(score=min_eval, move=best_move)

    def _evaluate(self, board: chess.Board, maximizing_color: bool) -> int:
        if board.is_checkmate():
            if board.turn == maximizing_color:
                return -100_000
            return 100_000
        if board.is_stalemate() or board.is_insufficient_material() or board.is_fifty_moves():
            return 0

        white_score = self._score_color(board, chess.WHITE)
        black_score = self._score_color(board, chess.BLACK)

        white_mobility = self._mobility(board, chess.WHITE)
        black_mobility = self._mobility(board, chess.BLACK)

        white_king_safety = self._king_safety(board, chess.WHITE)
        black_king_safety = self._king_safety(board, chess.BLACK)

        score = (
            (white_score - black_score)
            + (white_mobility - black_mobility)
            + (white_king_safety - black_king_safety)
        )
        return score if maximizing_color == chess.WHITE else -score

    def _score_color(self, board: chess.Board, color: bool) -> int:
        score = 0
        for piece_type, base_value in PIECE_VALUES.items():
            for square in board.pieces(piece_type, color):
                score += base_value + self._piece_square_value(piece_type, square, color)
        return score

    def _piece_square_value(self, piece_type: chess.PieceType, square: chess.Square, color: bool) -> int:
        table = PIECE_SQUARE_TABLES[piece_type]
        table_square = square if color == chess.WHITE else chess.square_mirror(square)
        return table[table_square]

    def _mobility(self, board: chess.Board, color: bool) -> int:
        if board.turn == color:
            move_count = sum(1 for _ in board.legal_moves)
        else:
            temp = board.copy(stack=False)
            temp.turn = color
            move_count = sum(1 for _ in temp.legal_moves)
        return move_count * 3

    def _king_safety(self, board: chess.Board, color: bool) -> int:
        king_square = board.king(color)
        if king_square is None:
            return -500

        attacker_count = len(board.attackers(not color, king_square))
        castling_bonus = 20 if board.has_castling_rights(color) else 0

        file_idx = chess.square_file(king_square)
        rank_idx = chess.square_rank(king_square)
        pawn_shield = 0
        direction = 1 if color == chess.WHITE else -1
        shield_rank = rank_idx + direction

        if 0 <= shield_rank <= 7:
            for delta_file in (-1, 0, 1):
                shield_file = file_idx + delta_file
                if 0 <= shield_file <= 7:
                    shield_square = chess.square(shield_file, shield_rank)
                    piece = board.piece_at(shield_square)
                    if piece and piece.color == color and piece.piece_type == chess.PAWN:
                        pawn_shield += 8

        return castling_bonus + pawn_shield - (attacker_count * 18)

    def _ordered_moves(self, board: chess.Board) -> list[chess.Move]:
        # Captures first to improve alpha-beta efficiency.
        captures = []
        quiet = []
        for move in board.legal_moves:
            if board.is_capture(move):
                captures.append(move)
            else:
                quiet.append(move)
        return captures + quiet
