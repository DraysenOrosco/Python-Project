# import geopandas as gpd
# import matplotlib.pyplot as plt
# from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

# sat_scatter = None
# ax_global = None
# canvas_global = None

# def create_map(root):
#     global ax_global, canvas_global

#     world = gpd.read_file(
#         "https://naturalearth.s3.amazonaws.com/110m_cultural/ne_110m_admin_0_countries.zip"
#     )

#     fig, ax = plt.subplots(figsize=(14, 7))
#     world.plot(ax=ax, color="lightgreen", edgecolor="black")
#     ax.set_axis_off()

#     ax_global = ax

#     canvas = FigureCanvasTkAgg(fig, master=root)
#     canvas.draw()
#     canvas.get_tk_widget().pack(fill="both", expand=True)

#     canvas_global = canvas
# def update_satellites(sat_positions):
#     global sat_scatter, ax_global, canvas_global

#     if ax_global is None:
#         return

#     # clear old points
#     if sat_scatter:
#         sat_scatter.remove()

#     lats = [p[1] for p in sat_positions]
#     lons = [p[2] for p in sat_positions]

#     sat_scatter = ax_global.scatter(
#         lons, lats,
#         color="red",
#         s=10,
#         alpha=0.7
#     )

#     canvas_global.draw_idle()

import geopandas as gpd
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

# Global references
fig = None
ax = None
canvas = None
sat_scatter = None
sat_labels = []

def create_map(root):
    global fig, ax, canvas

    world = gpd.read_file(
        "https://naturalearth.s3.amazonaws.com/110m_cultural/ne_110m_admin_0_countries.zip"
    )

    fig, ax = plt.subplots(figsize=(16, 8), dpi=100)

    world.plot(
        ax=ax,
        color="#d8f3dc",
        edgecolor="black",
        linewidth=0.4
    )

    ax.set_xlim(-180, 180)
    ax.set_ylim(-90, 90)

    ax.set_aspect("equal")
    ax.set_xlabel("Longitude")
    ax.set_ylabel("Latitude")
    ax.set_title("Live Satellite Tracker")

    ax.grid(True, linestyle="--", alpha=0.3)

    canvas = FigureCanvasTkAgg(fig, master=root)

    widget = canvas.get_tk_widget()
    widget.pack(fill="both", expand=True)

    canvas.draw()


def update_satellites(sat_positions):
    global sat_scatter, sat_labels

    if ax is None:
        return

    # remove previous labels
    for label in sat_labels:
        label.remove()
    sat_labels.clear()

    lons = [sat[2] for sat in sat_positions]
    lats = [sat[1] for sat in sat_positions]

    # Create scatter once
    if sat_scatter is None:

        sat_scatter = ax.scatter(
            lons,
            lats,
            color="red",
            s=25,
            zorder=5
        )

    else:
        sat_scatter.set_offsets(list(zip(lons, lats)))

    # Draw labels
    for name, lat, lon in sat_positions:

        txt = ax.text(
            lon + 1,
            lat + 1,
            name,
            fontsize=7,
            color="navy",
            zorder=6
        )

        sat_labels.append(txt)

    canvas.draw_idle()