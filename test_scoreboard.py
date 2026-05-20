from board import Board
from player import AIPlayer


def print_case(name, board):
    ai = AIPlayer()
    s = ai.scoreBoard(board, 0)
    print(f"{name}: score={s}")
    print(" cells:", sorted(board.cells))


def case_empty():
    b = Board(10, 24)
    print_case("empty", b)


def case_bottom_block():
    b = Board(10, 24)
    b.cells.add((0, 23))
    b.cellcolor[(0, 23)] = 'blue'
    print_case("bottom_block", b)


def case_top_block():
    b = Board(10, 24)
    b.cells.add((0, 0))
    b.cellcolor[(0, 0)] = 'blue'
    print_case("top_block", b)


def case_hole_middle():
    b = Board(10, 24)
    # place a block at y=5 and y=7, leaving y=6 empty -> a "hole" between two blocks
    b.cells.add((0, 5))
    b.cells.add((0, 7))
    b.cellcolor[(0, 5)] = 'red'
    b.cellcolor[(0, 7)] = 'red'
    print_case("hole_middle", b)


if __name__ == '__main__':
    case_empty()
    case_bottom_block()
    case_top_block()
    case_hole_middle()
