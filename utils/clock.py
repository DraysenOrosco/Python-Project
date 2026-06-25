from tkinter import Label
from time import strftime

def create_clock(root):
    lbl = Label(
        root,
        font=("calibri", 30, "bold"),
        background="white",
        foreground="black"
    )
    lbl.pack()

    def update_time():
        lbl.config(text=strftime("%H:%M:%S %p"))
        lbl.after(1000, update_time)

    update_time()