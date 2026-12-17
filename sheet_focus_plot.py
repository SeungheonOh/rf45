"""Run python sheet_focus_plot.py with Matplotlib installed to plot the straight-rail study."""
from matplotlib.figure import Figure
import numpy as np

from mechanism import OUT, lens, motion, travel
from sheet_check import blur_envelope, calibrate, grid, image_extension, position


paper = "#fbfaf7"
ink = "#142f44"
muted = "#486177"
teal = "#006b68"
orange = "#e67520"
red = "#ae3648"
blue = "#3658a1"


def panel(figure, bottom, height, title, unit, limits, ticks):
    axis = figure.add_axes([.088, bottom, .872, height], facecolor=paper)
    axis.set_title(title, loc="left", color=ink, fontsize=13, weight="bold", pad=11)
    axis.set_title(unit, loc="right", color=muted, fontsize=10, pad=11)
    axis.set(xlim=(0, travel), ylim=limits, xticks=np.arange(0, travel+1), yticks=ticks)
    axis.spines[:].set_visible(False)
    axis.tick_params(length=0, colors=muted, pad=6, labelsize=10)
    axis.set_axisbelow(True)
    axis.grid(axis="y", lw=.7, color="#d4dce0")
    for station in (0, travel/2, travel):
        axis.axvline(station, lw=1, color="#bbcbd1", ls=(0, (2, 3)))
    return axis


def draw():
    assert travel == 14
    params, _ = calibrate(3, 0)
    nominal = tuple(value[-1, 0] for value in params)
    actual = position(*nominal, grid)
    target = motion(grid).theta
    residual = np.degrees(actual-target)*3600
    stations = [0, len(grid)//2, len(grid)-1]
    np.testing.assert_allclose(residual[stations], 0, atol=1e-6)
    image = image_extension(actual)
    nominal_blur = 1000*lens.pupil_f4_diameter*abs(image-grid)/(lens.pupil_at_infinity+image)
    stress, _ = calibrate(3, .010)
    tighter = 1000*blur_envelope(stress, .035, .015)
    looser = 1000*blur_envelope(stress, .035, .02073344)
    limit = 1000*lens.blur_limit

    figure = Figure(figsize=(10, 10.2), facecolor=paper)
    figure.text(.065, .959, "Rangefinder focus with a straight track", color=ink, fontsize=22, weight="bold")
    figure.text(.067, .928, "Nikkor-SW 65 mm f/4    /    150 mm baseline    /    Model calibrated at 0, 7 and 14 mm",
                color=muted, fontsize=11)

    rotation = panel(figure, .593, .255, "Mirror rotation from infinity", "Degrees", (-.22, 9.12), range(0, 10, 2))
    rotation.plot(grid, np.degrees(target), lw=5.5, color=teal, label="Required by the optical model")
    rotation.plot(grid, np.degrees(actual), lw=2.5, color="#ffac52", ls=(0, (4, 3)), label="Straight track + roller")
    rotation.plot(grid, np.degrees(target[-1])*grid/travel, lw=1.5, color=muted, ls=(0, (2, 3)),
                  label="Constant ratio for comparison")
    rotation.legend(loc="upper left", handlelength=3.5, frameon=False, labelcolor=ink, fontsize=10)
    middle = stations[1]
    middle_angle = np.degrees(actual[middle])
    rotation.scatter(grid[middle], middle_angle, s=55, color=teal, ec=paper, zorder=5)
    rotation.text(6.83, middle_angle+.42, f"{middle_angle:.3f}°", ha="right", color=teal, weight="bold", fontsize=11)
    linear_middle = np.degrees(target[-1])/2
    rotation.scatter(grid[middle], linear_middle, s=36, color=muted, ec=paper, zorder=5)
    rotation.text(7.18, linear_middle-.38, f"{linear_middle:.3f}° if linear", va="top", color=muted)
    rotation.text(13.92, 6.35, f"{np.degrees(actual[-1]):.3f}° at close focus", ha="right", color=teal, weight="bold")

    difference = panel(figure, .369, .139, "Straight track minus required rotation", "Arcseconds  (1° = 3,600″)",
                       (-.45, .34), [-.3, 0, .3])
    difference.axhline(0, color=muted, lw=1)
    difference.fill_between(grid, 0, residual, color=orange, alpha=.15)
    difference.plot(grid, residual, color="#b45318", lw=2)
    difference.scatter(grid[stations], residual[stations], s=43, color=ink, ec=paper, zorder=3, clip_on=False)
    peak = np.argmax(abs(residual))
    difference.scatter(grid[peak], residual[peak], color="#b45318", s=25, zorder=3)
    difference.text(grid[peak]+.27, residual[peak]-.048, f"{residual[peak]:+.3f}″ at {grid[peak]:.2f} mm",
                    color="#9f4411", fontsize=10, weight="bold")
    difference.text(13.94, -.38, f"Curve mismatch alone: {nominal_blur.max():.3f} µm peak blur",
                    ha="right", fontsize=10, color=ink)

    blur = panel(figure, .138, .143, "Modeled f/4 defocus on film", "Blur diameter  (µm)", (39, 54), [40, 45, 50])
    blur.axhspan(limit, 54, color="#f9e6e3")
    blur.axhline(limit, ls=(0, (4, 3)), lw=1.3, color=red)
    blur.text(.12, limit+.75, f"{limit:.0f} µm limit", color=red, weight="bold")
    blur.plot(grid, tighter, lw=2.5, color=teal)
    blur.plot(grid, looser, lw=2.5, color=blue, ls=(0, (5, 2)))
    blur.text(.42, 47.63, f"20.73 µm contact error   /   {looser.max():.2f} µm peak", color=blue, weight="bold")
    blur.text(13.92, 42.6, f"15 µm contact error   /   {tighter.max():.2f} µm peak", ha="right", color=teal, weight="bold")
    blur.set_xlabel("Lens extension from infinity (mm)   ·   All three plots", color=ink, fontsize=11, labelpad=8)
    figure.text(.065, .044, "Bottom plot: largest blur at each setting across sampled tolerances, not measured performance.",
                color=muted, fontsize=10)
    figure.text(.065, .023, "Both cases include ±10 µm calibration error and 35 µm input drift. Contact error is normal to the track.",
                color=muted, fontsize=10)
    for suffix in ("png", "pdf"):
        figure.savefig(OUT/"checks"/f"sheet_focus.{suffix}", dpi=180, metadata={"Title": "Straight-track rangefinder focus"})


if __name__ == "__main__":
    draw()
