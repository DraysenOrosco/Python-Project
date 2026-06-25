from tkinter import Tk
from clock import create_clock
from map_view import create_map, update_satellites
from satelliteData import load_tles, get_positions

root = Tk()
root.title("Dashboard")
root.geometry("2560x1440")

create_clock(root)
create_map(root)

sats = load_tles()

def refresh():
    positions = get_positions(sats)
    update_satellites(positions)
    root.after(1000, refresh)

refresh()

root.mainloop()
