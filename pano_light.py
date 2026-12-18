"""Fraction of the exit pupil seen from the film, not measured lens illumination."""
import csv
import math

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from body import layout
from mechanism import lens
from pano35 import CUP, FUNNEL_END, HEIGHT, WIDTH


def pupil(stop, samples):
    radius = lens.pupil_f4_diameter * 2 / stop
    points = np.arange(samples)
    return radius*np.sqrt((points+.5)/samples)*np.exp(1j*points*math.pi*(3-math.sqrt(5)))


def transmission(extension, stop, samples=384):
    seat = layout.insert_face
    rim = layout.retention
    lip = layout.box_front + layout.pattern.collar.height - layout.baffle.bore_lead
    pupil_y = lens.pupil_at_infinity + extension
    offset = layout.pattern.bolt_PCD/2
    nut = seat - rim.nut_height
    tip = layout.grip_face + layout.pattern.flange_thickness - rim.inset - rim.screw
    rear = lens.register + extension - lens.rear_projection
    grid_x = np.arange(0, WIDTH/2+.1, .5)
    grid_z = np.arange(0, HEIGHT/2+.1, .5)
    film = grid_x + 1j*grid_z[:, None]
    back = np.zeros(film.shape, int)
    mount = np.zeros_like(back)
    cell = np.zeros_like(back)
    normals = np.exp(-1j*math.pi*np.arange(6)/3)
    for point in pupil(stop, samples):
        slope = (point-film)/pupil_y
        at_seat = film+seat*slope
        box = abs(at_seat) <= rim.chamber_radius
        length = np.maximum(abs(slope)**2, 1e-12)
        dot = (film*slope.conjugate()).real
        delta = dot**2 - length*(abs(film)**2-rim.chamber_radius**2)
        transition = np.maximum(CUP, (-dot-np.sqrt(np.maximum(delta, 0)))/length)
        limit = WIDTH/2 + (FUNNEL_END-WIDTH)/2*(transition-1)/(seat-1)
        box &= abs(film.real+transition*slope.real) <= limit
        back += box
        visible = box & (abs(at_seat) <= rim.mouth_radius)
        visible &= abs(film+lip*slope) <= layout.baffle.tube_ID/2
        nearest = np.clip(((offset-film)*slope.conjugate()).real/length, tip, seat)
        visible &= abs(film+nearest*slope-offset) > 1.5
        entry, leave = nut, seat
        for normal in normals:
            rate = (normal*slope).real
            gap = rim.nut_AF/2 - (normal*(film-offset)).real
            crossing = gap/np.where(abs(rate)<1e-14, 1e-14, rate)
            entry = np.maximum(entry, np.where(rate < 0, crossing, nut))
            leave = np.minimum(leave, np.where(rate >= 0, crossing, seat))
        visible &= entry > leave
        mount += visible
        cell += visible & (abs(film+rear*slope) <= 24.7)
    def reflect(values):
        top = np.concatenate((values[:, :0:-1], values), axis=1)
        return np.vstack((top[:0:-1], top))/samples
    return [reflect(values) for values in (back, mount, cell)]


def plot(folder, maps):
    image = Image.new("RGB", (1560, 1070), "#101b27")
    draw = ImageDraw.Draw(image)
    def label(left, top, title, size=24, color="#e9f1f3"):
        draw.text((left, top), title, font=ImageFont.load_default(size), fill=color)
    label(72, 42, f"TOYO / 65     +     PANORAMA  {WIDTH:g}", 24, "#e3af60")
    label(70, 83, "How much of the exit pupil reaches the film?", 46)
    label(72, 158, f"Nikkor SW 65 mm     /     f/16     /     {WIDTH:g} x {HEIGHT:g} mm     /     sleeve, screws, nuts and rear rim", 25)
    colors = np.array([[20, 29, 38], [159, 67, 44], [227, 153, 66], [244, 211, 128], [180, 230, 213]])
    def palette(values):
        return np.stack([np.interp(4*values, np.arange(5), channel) for channel in colors.T], axis=2).astype("uint8")
    scale = 1320/WIDTH
    height = round(scale*HEIGHT)
    for index, (title, matrix) in enumerate(maps):
        top = 264+365*index
        label(72, top-49, title, 28)
        label(1000, top-46, f"End midpoint: {matrix[len(matrix)//2, 0]:.1%}     Corner: {matrix[0, 0]:.1%}", 22)
        image.paste(Image.fromarray(palette(matrix)).resize((1320, height)), (155, top))
        draw.rectangle((154, top-1, 1475, top+height), outline="#658092", width=2)
        for position in np.linspace(-WIDTH/2, WIDTH/2, 7):
            left = 815+scale*position
            draw.line((left, top+height, left, top+height+7), fill="#dce4e9", width=2)
            label(left-12, top+height+10, f"{position:g}", 18)
        for level in (HEIGHT/2, 0, -HEIGHT/2):
            label(80, top+height/2-10-level*scale, f"{level:g}", 20)
    gradient = np.linspace(0, 1, 386)[None, :]
    image.paste(Image.fromarray(palette(gradient)).resize((386, 21)), (152, 977))
    label(100, 973, "0%", 22)
    label(555, 973, "100%", 22)
    label(665, 973, "Geometric estimate only. No natural falloff or refraction.", 22, "#b2c5d1")
    image.save(folder/"coverage.png")


def coverage(folder):
    report, maps = {}, []
    with (folder/"coverage.csv").open("w", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(["extension_mm", "f_number", "x_mm", "z_mm", "back", "with_mount", "with_rear_rim"])
        for extension in (0, lens.travel):
            for stop in (16, 4):
                matrices = transmission(extension, stop)
                if stop == 16:
                    maps.append(("Infinity" if extension == 0 else f"Close focus   /   +{extension} mm", matrices[-1]))
                result = {}
                for label, values in zip(("back", "plus_mount", "plus_rear_rim"), matrices):
                    center = values[len(values)//2]
                    cols = np.where(values.min(axis=0) == 1)[0]
                    result[label] = dict(full_height_unclipped_width_mm=float((cols[-1]-cols[0])*.5),
                                         center_fraction=float(center[len(center)//2]),
                                         end_midpoint_fraction=float(center[-1]), corner_fraction=float(values[0, -1]))
                    assert result[label]["center_fraction"] == 1
                report[f"extension_{extension}_f{stop}"] = result
                for row, column in np.ndindex(matrices[0].shape):
                    writer.writerow([extension, stop, column*.5-WIDTH/2, HEIGHT/2-row*.5,
                                     *[round(matrix[row, column], 4) for matrix in matrices]])
    plot(folder, maps)
    return report
