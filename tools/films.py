"""Pictures of the README. Everything about the river comes from `film_data()`, the same numbers as on the page.

python tools/films.py                  all drawings and charts
python tools/films.py --media FOLDER   also the photos and footage of the event (originals: not in the repository)
"""

from __future__ import annotations

import argparse
import json
import random
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "tools" / "style"), str(ROOT / "src")]

import okna as o  # noqa: E402
import wykres  # noqa: E402
from okna import Box  # noqa: E402
from ostre import Ostry, kadr, klip, zapisz  # noqa: E402

from flood_decision.film_data import film_data  # noqa: E402

OUT = ROOT / "docs" / "assets"
D = film_data()
KAMIENIEC = "bardo_kamieniec_reach"
LAND, RIVER, OVER, MARK = (226, 232, 214), (16, 82, 206), (208, 32, 32), (242, 178, 51)
# Offset of the label from its square and the anchor, in units.
LABELS = {
    "upper_nysa": (0, 16, "la"),
    "biala_ladecka": (34, 8, "lm"),
    "klodzko_reach": (-10, -4, "rs"),
    "bardo_kamieniec_reach": (-6, -11, "ms"),
    "topola_kozielno_reach": (-10, 13, "ma"),
    "otmuchow_reach": (10, 13, "ma"),
    "nysa_reach": (0, -12, "ms"),
    "downstream_lewin_brzeg": (-10, -8, "rs"),
}


def clock(hour: float) -> str:
    start = datetime.fromisoformat(D["start"].replace("Z", "+00:00")).astimezone(UTC)
    return (start + timedelta(hours=int(hour))).strftime("%d.%m. %H:00")


def draw_map(w: int, h: int, hour: int, flows: dict, place: str | None = None, text: int = 11) -> Image.Image:
    """River at one hour: width is the flow, red is above the threshold, blue strokes are the rain of that hour."""
    k = 4
    im = Image.new("RGB", (w * k, h * k), LAND)
    d = ImageDraw.Draw(im)
    left, right, top, bottom = 16.36, 17.80, 50.90, 50.06
    scale = min(w / ((right - left) * 0.636), h / (top - bottom))
    ox, oy = (w - (right - left) * 0.636 * scale) / 2, (h - (top - bottom) * scale) / 2

    def at(point):
        return (ox + (point[0] - left) * 0.636 * scale) * k, (oy + (top - point[1]) * scale) * k

    rng = random.Random(hour)
    for node, point in D["points"].items():
        x, y = at(point)
        for _ in range(int(D["rain"][node][hour] * 6)):
            a, b = x + rng.gauss(0, 24) * k, y + rng.gauss(0, 20) * k
            d.line([(a, b), (a - 2 * k, b + 6 * k)], fill=(120, 150, 190), width=k // 2)
    for casing in (True, False):
        for line in D["lines"]:
            flow = flows[line["node_id"]][hour]
            width = (1.4 + flow / 95) * k * w / 300
            colour = OVER if flow > D["threshold"][line["node_id"]] else RIVER
            points = [at(p) for p in line["points"]]
            grow, fill = (1.5 * k, (255, 255, 255)) if casing else (0, colour)
            d.line(points, fill=fill, width=round(width + grow), joint="curve")
            for x, y in points:
                r = (width + grow) / 2
                d.ellipse([x - r, y - r, x + r, y + r], fill=fill)
    im = im.resize((w * 2, h * 2), Image.LANCZOS)
    d = ImageDraw.Draw(im)
    font = ImageFont.truetype(str(o.FONTS / "LiberationSans-Regular.ttf"), 2 * text)
    bold = ImageFont.truetype(str(o.FONTS / "LiberationSans-Bold.ttf"), 2 * text)
    small = w < 400
    for node, point in D["points"].items():
        x, y = (v * 2 / k for v in at(point))
        side = 7 if node == place else 5
        d.rectangle([x - side, y - side, x + side, y + side], fill=MARK if node == place else "white", outline="black")
        dx, dy, anchor = LABELS[node]
        if small and node in ("topola_kozielno_reach", "otmuchow_reach"):
            continue
        if small and node == "biala_ladecka":
            dx = 22
        if small and node == "nysa_reach":  # there is no room above: the label of Kamieniec
            dx, dy, anchor = 4, 13, "ma"
        label = f"{D['names'][node]} {flows[node][hour]}"
        d.text((x + 2 * dx, y + 2 * dy), label, "black", bold if node == place else font, anchor, stroke_width=4,
               stroke_fill=LAND)  # fmt: skip
    return im


def rows(sizes: list[str], step: float) -> list[tuple[str, float, dict]]:
    """Places with a position between their rank before and now, `step` from 0 to 1."""
    old, new = (D["ranking"][s] for s in sizes)
    rank = {p["node_id"]: i for i, p in enumerate(old)}
    ease = step * step * (3 - 2 * step)
    return [(p["node_id"], rank[p["node_id"]] * (1 - ease) + i * ease, p) for i, p in enumerate(new)]


def draw_places(s: Ostry, x: int, y: int, w: int, sizes: list[str], step: float) -> None:
    c = s.window(x, y, w, 222, "places.exe", "chart", status=["prototype, not a warning system"])
    s.text(c.x + 8, c.y + 5, f"New storage: {sizes[1]} million m³", "uib", o.NAVY)
    best = D["ranking"][sizes[1]][0]["risk_points_per_m_eur"]
    for node, rank, p in sorted(rows(sizes, step), key=lambda r: -r[1]):
        b = Box(c.x + 5, c.y + 24 + round(rank * 48), c.w - 10, 45)
        s.raised(b)
        s.text(b.x + 7, b.y + 5, D["names"][node], "uib")
        s.text(b.x + 7, b.y + 19, f"{p['risk_reduction_percent']:.0f} % less risk, {p['cost_m_eur']:.0f} M€", "small")
        bar = round((b.w - 14) * p["risk_points_per_m_eur"] / best)
        s.rect(Box(b.x + 7, b.y + 35, bar, 5), o.NAVY)


def banner() -> None:
    n, sizes = 80, ["5", "10", "25", "50"]
    frames = []
    for i in range(n):
        hour = 44 + round(i * 1.6)
        part, inside = divmod(i, n // len(sizes))
        s = Ostry(840, 280)
        c = s.window(8, 10, 290, 236, "flood-copilot", "flood", menu=["File", "View", "Help"],
                     status=["CASSINI Hackathon", "Wrocław 2026"])  # fmt: skip
        s.text(c.x + 9, c.y + 4, "Flood copilot", "h1", o.NAVY)
        s.lines(c.x + 10, c.y + 50, ["Which place on a river should", "get new flood storage first?"], "lead", step=19)
        for j, (icon, line) in enumerate(
            [("flood", "Storm Boris, September 2024"), ("wave", "8 reaches, hour by hour"),
             ("cup", "5th of 21 teams")]):  # fmt: skip
            s.icon(icon, c.x + 10, c.b - 62 + j * 20, 16)
            s.text(c.x + 33, c.b - 60 + j * 20, line, "ui")
        c = s.window(302, 14, 318, 228, "river.exe", "wave", status=[clock(hour) + " UTC", "flow in m³/s, model"])
        b = Box(c.x + 1, c.y + 1, c.w - 2, c.h - 2)
        s.foto(b, draw_map(b.w, b.h, hour, D["before"], text=10))
        draw_places(s, 624, 20, 208, [sizes[part - 1], sizes[part]], min(1.0, inside / 6))
        s.taskbar(
            [("flood", "flood-copilot"), ("wave", "river.exe"), ("chart", "places.exe")], clock(hour)[:5], active=1
        )
        frames.append(s.gotowa())
    print("banner", zapisz(frames, OUT / "banner.webp", 125, 80))


def curve(w: int, h: int, hour: int, size: str) -> Image.Image:
    """Flow at Kamieniec up to `hour`, without and with new storage there."""
    before, after = D["before"][KAMIENIEC], D["after"][size][KAMIENIEC][KAMIENIEC]
    fig, ax = wykres.plt.subplots(figsize=(w / 72, h / 72), dpi=144)
    ax.axhline(D["threshold"][KAMIENIEC], color=wykres.RED, ls="--", lw=1.2)
    ax.text(38, D["threshold"][KAMIENIEC] + 12, f"threshold {D['threshold'][KAMIENIEC]}", color=wykres.RED, fontsize=9)
    t = np.arange(hour + 1)
    ax.fill_between(t, before[: hour + 1], after[: hour + 1], color="#f2b233", alpha=0.5, lw=0)
    ax.plot(t, before[: hour + 1], color=wykres.NAVY, label="without new storage")
    ax.plot(t, after[: hour + 1], color=wykres.GREEN, label=f"with {size} million m³ here")
    ax.set(xlim=(36, 180), ylim=(0, 900), ylabel="m³/s, model", xticks=range(48, 181, 24))
    ax.set_xticklabels([clock(x)[:6] for x in range(48, 181, 24)])
    ax.legend(loc="upper right", fontsize=9)
    fig.canvas.draw()
    im = Image.fromarray(np.asarray(fig.canvas.buffer_rgba())[..., :3].copy())
    wykres.plt.close(fig)
    return im.resize((2 * w, 2 * h), Image.LANCZOS) if im.size != (2 * w, 2 * h) else im


def storm_frame(hour: int, sharp: bool = True):
    s = Ostry(840, 420)
    flows = D["after"]["10"][KAMIENIEC]
    c = s.window(8, 8, 440, 372, "river.exe: 10 million m³ at Kamieniec", "wave",
                 status=[clock(hour) + " UTC", "width: flow in the model, red: above the threshold"])  # fmt: skip
    b = Box(c.x + 1, c.y + 1, c.w - 2, c.h - 2)
    s.foto(b, draw_map(b.w, b.h, hour, flows, KAMIENIEC, text=12))
    c = s.window(
        454, 8, 378, 372, "Kamieniec Ząbkowicki", "chart", status=["yellow: water held back, then let out again"]
    )
    b = Box(c.x + 1, c.y + 1, c.w - 2, c.h - 2)
    s.foto(b, curve(b.w, b.h, hour, "10"))
    s.taskbar([("wave", "river.exe"), ("chart", "Kamieniec Ząbkowicki")], clock(hour), active=0)
    return s.gotowa()


def storm() -> None:
    hours = list(range(40, 176, 2))
    frames = [storm_frame(h) for h in hours]
    print("storm", zapisz(frames, OUT / "storm.webp", [125] * (len(frames) - 1) + [2000], 80))


def charts() -> None:
    plt, results = wykres.plt, json.loads((ROOT / "results.json").read_text("utf-8"))
    names = {"upper_nysa": "Upper Nysa", "biala_ladecka": "Biała Lądecka", KAMIENIEC: "Kamieniec"}
    colours = {KAMIENIEC: wykres.NAVY, "biala_ladecka": wykres.TEAL, "upper_nysa": wykres.GOLD}

    old, new = results["hackathon_model"], results["hourly_model"]["ranking_by_storage_mcm"]["10"][0]
    tiny, sizes = results["hourly_model"]["kamieniec"], ["no new\nstorage", "1000 m³", "10 million m³"]
    fig, (a, b) = plt.subplots(1, 2, figsize=(8.6, 3.5), sharey=True)
    a.bar(
        sizes,
        [old["peak_before_m3s"], old["why"]["by_storage"][0]["peak_after_m3s"], old["peak_after_m3s"]],
        color=[wykres.GRAY, wykres.RED, wykres.RED],
    )
    a.set(title="Model of the hackathon", ylabel="highest flow at Kamieniec, m³/s", ylim=(0, 980))
    b.bar(
        sizes,
        [new["peak_before_m3s"], tiny["lowest_peak_with_1000_m3_m3s"], new["peak_after_m3s"]],
        color=[wykres.GRAY, wykres.NAVY, wykres.NAVY],
    )
    b.set(title="Hourly model, water has a volume")
    for ax in (a, b):
        ax.bar_label(ax.containers[0], fmt="%.0f", fontweight="bold")
        ax.grid(axis="x", visible=False)
    needed = results["hourly_model"]["kamieniec"]["storage_needed_for_the_peak_it_showed_mcm"]
    print(
        wykres.okno(
            fig,
            OUT / "two_models.png",
            "same_storm_two_models.csv",
            "chart",
            status=[f"for {old['peak_after_m3s']:.0f} m³/s the hourly model needs {needed:.0f} million m³"],
        )
    )

    fig, axes = plt.subplots(1, 2, figsize=(8.6, 3.5), sharey=True)
    for ax, wrong in zip(axes, ("10", "20"), strict=True):
        shares, start = results["trust"]["first_place_share"], np.zeros(4)
        for node, colour in colours.items():
            v = np.array([100 * shares[size][wrong][node] for size in shares])
            bars = ax.bar(list(shares), v, bottom=start, color=colour, label=names[node], width=0.7)
            ink = "k" if colour == wykres.GOLD else "w"
            ax.bar_label(bars, [f"{x:.0f}" if x >= 5 else "" for x in v], label_type="center", color=ink)
            start += v
        ax.set(title=f"Every input wrong by up to {wrong} %", xlabel="new storage, million m³", ylim=(0, 100))
        ax.grid(axis="x", visible=False)
    axes[0].set_ylabel("first place, % of 1000 trials")
    fig.legend(*axes[0].get_legend_handles_labels(), loc="outside upper center", ncols=3)
    print(wykres.okno(fig, OUT / "trust.png", "who_is_first.csv", "chart", status=["results.json", "trust"]))

    gauges = results["hourly_model"]["peaks_against_gauges"]
    fig, ax = plt.subplots(figsize=(8.6, 3.0))
    x = np.arange(len(gauges))
    for shift, key, colour, label in ((-0.2, "observed_day_m3s", wykres.GRAY, "gauge, IMGW-PIB"),
                                      (0.2, "model_day_m3s", wykres.NAVY, "model, nothing fitted")):  # fmt: skip
        ax.bar_label(ax.bar(x + shift, [g[key] for g in gauges], 0.38, color=colour, label=label), fmt="%.0f")
    for i, g in enumerate(gauges):
        ax.text(
            i + 0.2, g["model_day_m3s"] / 2, f"{g['difference_percent']:.0f} %", color="w", ha="center", va="center"
        )
    labels = [g["station"] + ("*" if g["node_id"] == "klodzko_reach" else "") for g in gauges]
    ax.set(xticks=x, xticklabels=labels, ylabel="highest daily flow, m³/s", ylim=(0, 1150))
    ax.grid(axis="x", visible=False)
    ax.legend(loc="upper left", ncols=2)
    print(
        wykres.okno(
            fig,
            OUT / "gauges.png",
            "gauges.csv",
            "wave",
            status=["Nysa Kłodzka, September 2024", "* calculated back, not read from the archive"],
        )
    )


# Name fields on the badges of the organisers in the photo of the stage, pixels of the cropped picture.
BADGES = [(304, 558, 343, 602), (1016, 578, 1067, 620), (1275, 486, 1341, 532)]


def without_names(picture: Image.Image, fields: list[tuple[int, int, int, int]]) -> Image.Image:
    """Every field becomes one colour, its median, with a soft edge. No letters are left to be sharpened again."""
    for x0, y0, x1, y1 in fields:
        part = picture.crop((x0, y0, x1, y1))
        mask = Image.new("L", part.size, 0)
        mask.paste(255, (3, 3, part.width - 3, part.height - 3))
        flat = Image.new("RGB", part.size, tuple(int(v) for v in np.median(np.asarray(part), axis=(0, 1))))
        picture.paste(flat, (x0, y0), mask.filter(ImageFilter.BoxBlur(1)))
    return picture


# other teams in the background of table.jpg: (left, top, right, bottom) of each head
STRANGERS = [(108, 58, 158, 106), (448, 16, 486, 54), (494, 47, 534, 88)]


def without_faces(picture: Image.Image, fields: list[tuple[int, int, int, int]]) -> Image.Image:
    """Every head becomes 2 x 2 mean colours, drawn as one soft spot. Nothing of the face is left."""
    for x0, y0, x1, y1 in fields:
        part = picture.crop((x0, y0, x1, y1))
        spot = part.resize((2, 2), Image.Resampling.BOX).resize(part.size, Image.Resampling.BICUBIC)
        mask = Image.new("L", part.size, 0)
        ImageDraw.Draw(mask).ellipse((3, 3, part.width - 4, part.height - 4), fill=255)
        picture.paste(spot, (x0, y0), mask.filter(ImageFilter.GaussianBlur(1.5)))
    return picture


def event(media: Path) -> None:
    """Footage and photos of the hackathon."""
    n, fps = 28, 9
    s = Ostry(840, 300)
    w, h = Ostry.picture_size(414, 284)
    stage = klip(media / "wideo/raw/N4_wroclaw_scena.ivf", 0, n / fps, fps, w, h, cy=0.75, ostrosc=0.25)
    selfie = klip(
        media / "wideo/raw/V95_wroclaw_selfie.ivf", 0, n / fps, fps, w, h, eq="gamma=1.5:contrast=0.96", ostrosc=0.3
    )
    m = min(len(stage), len(selfie))
    frames = []
    for i in range(m):
        s = Ostry(840, 300)
        s.player(4, 8, 414, 284, "stage.avi  24.04.2026", "camera", stage[i], i / m, f"00:{i // fps:02d}", active=False)
        s.player(422, 8, 414, 284, "after.avi  26.04.2026", "camera", selfie[i], i / m, f"00:{i // fps:02d}")
        frames.append(s.gotowa())
    print("event", zapisz(frames + frames[-2:0:-1], OUT / "event.webp", 1000 // fps, 80))
    pictures = {
        "team": [("foto/mail/cassini_4.jpg", "stage.jpg", 824, 470, 0.5, 0.42, 1.0)],
        "days": [
            ("foto/uczelnia/cassini_1_wywiad_kapibara.jpg", "interview.jpg", 404, 280, 0.62, 0.35, 1.0),
            ("foto/mail/cassini_3.jpg", "table.jpg", 404, 280, 0.5, 0.45, 1.0),
        ],
    }
    for name, photos in pictures.items():
        w, h = photos[0][2:4]
        s = Ostry(len(photos) * (w + 16), h + 44)
        for i, (file, title, w, h, cx, cy, zoom) in enumerate(photos):
            c = s.window(4 + i * (w + 14), 6, w + 10, h + 30, title, "camera_photo")
            with Image.open(media / file) as photo:
                picture = kadr(photo, w, h, cx, cy, zoom)
            if name == "team":
                picture = without_names(picture, BADGES)
            if title == "table.jpg":
                picture = without_faces(picture, STRANGERS)
            s.foto(Box(c.x + 1, c.y + 1, w, h), picture)
        Image.fromarray(s.gotowa()).save(OUT / f"{name}.webp", quality=86, method=6)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("what", nargs="*", default=["banner", "storm", "charts"])
    parser.add_argument("--media", type=Path)
    args = parser.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    for step in args.what:
        {"banner": banner, "storm": storm, "charts": charts}[step]()
    if args.media:
        event(args.media)
