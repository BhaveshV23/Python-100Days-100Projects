import os


def clear_screen():
  os.system("cls" if os.name == "nt" else "clear")


def print_board(board):
  """Prints the current 3x3 board with position guides."""
  print("\n")
  for i in range(0, 9, 3):
    print(f" {board[i]} | {board[i + 1]} | {board[i + 2]} ")
    if i < 6:
      print("---|---|---")
  print("\n")


def check_winner(board, player):
  """Checks all rows, columns, and diagonals for a win."""
  win_combinations = [
      (0, 1, 2),
      (3, 4, 5),
      (6, 7, 8),  # Rows
      (0, 3, 6),
      (1, 4, 7),
      (2, 5, 8),  # Columns
      (0, 4, 8),
      (2, 4, 6),  # Diagonals
  ]
  return any(
      board[a] == board[b] == board[c] == player for a, b, c in win_combinations
  )


def is_draw(board):
  """Returns True if all cells are filled with X or O."""
  return all(cell in ("X", "O") for cell in board)


def play_game():
  # Cells start numbered 1-9 so players can easily pick a spot
  board = [str(i) for i in range(1, 10)]
  current_player = "X"

  while True:
    clear_screen()
    print("=== TIC TAC TOE ===")
    print("Player 1: X  |  Player 2: O")
    print_board(board)

    # Get valid move
    move = input(f"Player {current_player}, choose a position (1-9): ").strip()

    if not move.isdigit() or not (1 <= int(move) <= 9):
      input("Invalid input. Enter a number from 1 to 9. Press Enter to retry.")
      continue

    idx = int(move) - 1
    if board[idx] in ("X", "O"):
      input("That spot is already taken! Press Enter to choose another.")
      continue

    # Place mark
    board[idx] = current_player

    # Check end conditions
    if check_winner(board, current_player):
      clear_screen()
      print("=== TIC TAC TOE ===")
      print_board(board)
      print(f"Player {current_player} wins! 🎉")
      break

    if is_draw(board):
      clear_screen()
      print("=== TIC TAC TOE ===")
      print_board(board)
      print("It's a draw! 🤝")
      break

    # Switch player
    current_player = "O" if current_player == "X" else "X"


def main():
  while True:
    play_game()
    again = input("\nPlay again? (y/n): ").strip().lower()
    if again != "y":
      print("Thanks for playing!")
      break


if __name__ == "__main__":
  main()