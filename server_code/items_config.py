"""What Mafia Camp sells (ItemShop.py is the shared engine). Nobody has an account here, so everything can be bought as a
guest: the buyer keeps the link #pass/<Stripe session>, and the server looks the payment up again every time (nights.py).

Never for sale: playing with friends, the work-safe setting, the practice round, quiet player help, sitting out,
playing from a meeting room, the season score, deleting anything.
"""
APP_NAME = "Mafia Camp"
PRODUCTS = {
  "night": {"name": "Night pack", "price": 9, "guest": True, "kind": "unlock", "capture": "automatic",
            "description": "Winter cabin and Haunted train for every camp you start, and automatic evenings of two or three rounds."},
  "event": {"name": "Company evening", "price": 149, "guest": True, "kind": "unlock", "capture": "automatic", "invoice": True,
            "description": "One automatic evening for up to 50 people: up to five camps side by side, one invite link, one scoreboard, every theme."},
}
