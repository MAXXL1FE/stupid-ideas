import numpy as np
import matplotlib.pyplot as plt

def read_mixed_csv(filename):
    # Read header (column names)
    header = np.genfromtxt(filename, delimiter=",", dtype=str, max_rows=1)

    # Read data (as strings so text columns work)
    data = np.genfromtxt(filename, delimiter=",", dtype=str, skip_header=1)

    # If only 1 row, make it 2D
    if data.ndim == 1:
        data = data.reshape(1, -1)

    return header, data

def print_dataset(header, data):
    rows, cols = data.shape
    print("Rows:", rows, "| Cols:", cols)

    # Print header
    print("\nColumns:", header)

    # Nested loops to print values
    for i in range(rows):
        print(f"\nRow {i+1}:")
        for j in range(cols):
            print(f"  {header[j]}: {data[i][j]}")

def plot_steam_players(header, data):
    # Find column indexes using loops
    game_col = None
    steam_col = None

    for i in range(len(header)):
        if header[i] == "game":
            game_col = i
        if header[i] == "steam_current_players":
            steam_col = i

    if game_col is None or steam_col is None:
        print("Could not find 'game' or 'steam_current_players' columns.")
        return

    games = []
    steam_players = []

    
    for r in range(data.shape[0]):
        games.append(data[r][game_col])

        value = data[r][steam_col].strip()
    
        if value == "":
            value = "0"

        steam_players.append(float(value))

    # Plot
    plt.figure(figsize=(10, 5))
    plt.bar(games, steam_players)
    plt.xticks(rotation=70, ha="right")
    plt.xlabel("Game")
    plt.ylabel("Steam Current Players")
    plt.title("Popular Games - Steam Current Players")
    plt.tight_layout()
    plt.show()


filename = "popular_games_dataset_realistic_complete.csv"  

header, data = read_mixed_csv(filename)
print_dataset(header, data)
plot_steam_players(header, data)