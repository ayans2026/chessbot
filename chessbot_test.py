import chess
import chess.engine

engine = chess.engine.SimpleEngine.popen_uci("/usr/games/stockfish")
board = chess.Board()
board.push_san("e4")
board.push_san("e5")
board.push_san("Nf3")
board.push_san("Nf6")
board.push_san("Nxe5")
board.push_san("Nxe4")
board.push_san("Qf3")
board.push_san("d5")
board.push_san("Qxf7#")
print(board)
print(board.outcome())
engine.quit()