
import tkinter as tk
from tkinter import ttk, messagebox
import requests
import webbrowser

BASE_URL = "https://www.cheapshark.com/api/1.0"

HEADERS = {
    "User-Agent": "GameDealOSINT/1.0"
}

stores = {}


def load_stores():
    global stores

    try:
        response = requests.get(
            f"{BASE_URL}/stores",
            headers=HEADERS,
            timeout=20
        )
        response.raise_for_status()

        data = response.json()

        stores = {
            str(store["storeID"]): store["storeName"]
            for store in data
        }

    except requests.RequestException as error:
        stores = {}
        status.config(text=f"Store loading failed: {error}")


def search_game():
    game_name = search_entry.get().strip()

    if not game_name:
        messagebox.showwarning(
            "GameDeal",
            "Please enter a game name."
        )
        return

    search_button.config(state="disabled")
    status.config(text="Searching...")
    window.update_idletasks()

    for item in table.get_children():
        table.delete(item)

    try:
        response = requests.get(
            f"{BASE_URL}/games",
            params={"title": game_name, "limit": 10},
            headers=HEADERS,
            timeout=20
        )
        response.raise_for_status()

        results = response.json()

        if not results:
            status.config(text="No games found.")
            return

        game = results[0]
        game_id = game["gameID"]
        game_title = game["external"]

        status.config(text=f"Loading {game_title} prices...")
        window.update_idletasks()

        response = requests.get(
            f"{BASE_URL}/games",
            params={"id": game_id},
            headers=HEADERS,
            timeout=20
        )
        response.raise_for_status()

        game_data = response.json()
        deals = game_data.get("deals", [])

        if not deals:
            status.config(text="No prices available for this game.")
            return

        valid_deals = []

        for deal in deals:
            try:
                price = float(deal["price"])
                discount = round(float(deal["savings"]))

                store_id = str(deal["storeID"])
                store_name = stores.get(
                    store_id,
                    f"Store {store_id}"
                )

                deal_url = (
                    "https://www.cheapshark.com/redirect?dealID="
                    + str(deal["dealID"])
                )

                valid_deals.append({
                    "store": store_name,
                    "price": price,
                    "discount": discount,
                    "url": deal_url
                })

            except (KeyError, ValueError, TypeError):
                continue

        if not valid_deals:
            status.config(text="No valid prices found.")
            return

        valid_deals.sort(key=lambda x: x["price"])

        for deal in valid_deals:
            table.insert(
                "",
                "end",
                values=(
                    deal["store"],
                    f"${deal['price']:.2f}",
                    f"{deal['discount']}%"
                ),
                tags=(deal["url"],)
            )

        cheapest = valid_deals[0]

        status.config(
            text=(
                f"CHEAPEST: {cheapest['store']} - "
                f"${cheapest['price']:.2f}"
            )
        )

    except requests.RequestException as error:
        messagebox.showerror(
            "Connection Error",
            str(error)
        )

    except (ValueError, KeyError, TypeError) as error:
        messagebox.showerror(
            "Data Error",
            str(error)
        )

    finally:
        search_button.config(state="normal")


def open_store(event):
    selected = table.selection()

    if not selected:
        return

    item = selected[0]
    tags = table.item(item, "tags")

    if tags:
        webbrowser.open(tags[0])


window = tk.Tk()
window.title("GameDeal OSINT")
window.geometry("750x550")
window.configure(bg="#151515")

title = tk.Label(
    window,
    text="GAMEDEAL",
    font=("Arial", 30, "bold"),
    fg="#00ff99",
    bg="#151515"
)
title.pack(pady=25)

subtitle = tk.Label(
    window,
    text="SEARCH PC GAMES AND COMPARE PRICES",
    font=("Arial", 10),
    fg="white",
    bg="#151515"
)
subtitle.pack()

search_entry = tk.Entry(
    window,
    font=("Arial", 15),
    width=35
)
search_entry.pack(pady=20)

search_entry.bind(
    "<Return>",
    lambda event: search_game()
)

search_button = tk.Button(
    window,
    text="SEARCH GAME",
    command=search_game,
    bg="#00ff99",
    fg="black",
    font=("Arial", 12, "bold"),
    width=20
)
search_button.pack()

heading = tk.Label(
    window,
    text="AVAILABLE STORE PRICES",
    font=("Arial", 15, "bold"),
    fg="white",
    bg="#151515"
)
heading.pack(pady=25)

table = ttk.Treeview(
    window,
    columns=("Store", "Price", "Discount"),
    show="headings",
    height=10
)

table.heading("Store", text="STORE")
table.heading("Price", text="PRICE")
table.heading("Discount", text="DISCOUNT")

table.column("Store", width=280)
table.column("Price", width=170)
table.column("Discount", width=170)

table.pack(pady=10)

table.bind("<Double-1>", open_store)

status = tk.Label(
    window,
    text="Enter a game name to begin.",
    fg="#00ff99",
    bg="#151515",
    font=("Arial", 12, "bold"),
    wraplength=680
)
status.pack(pady=20)

load_stores()

window.mainloop()
