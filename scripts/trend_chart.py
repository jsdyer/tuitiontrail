"""Create dated tuition charts from the same annual cells as the HTML table."""
import math

from PIL import Image, ImageDraw, ImageFont


def font(size, bold=False):
    try:
        return ImageFont.truetype("DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf", size)
    except OSError:
        return ImageFont.load_default(size=size)


def draw_trend(path, field, place, values, status):
    """Values contain comparable numeric observations keyed by academic start year."""
    years = sorted(values)
    first, last = years[0], years[-1]
    highest = max(max(values.values()), 1)
    scale = 10 ** math.floor(math.log10(highest / 3))
    tick = next(n * scale for n in (1, 2, 2.5, 5, 10) if n * scale >= highest / 3)
    top = tick * math.ceil(highest / tick)
    image = Image.new("RGB", (1200, 630), "#faf8f1")
    draw = ImageDraw.Draw(image)
    ink, teal, muted, rust = "#18383c", "#236b71", "#49605e", "#9b4223"
    left, right, ytop, bottom = 150, 1140, 172, 480
    x = lambda year: left + (right - left) * (year - first) / (last - first)
    y = lambda cost: bottom - (bottom - ytop) * cost / top
    title = f"{place} · {field}" if field != "Total, field of study" else f"{place} · All fields of study"
    size = 42
    while size > 20 and draw.textlength(title, font=font(size, True)) > 1080:
        size -= 2
    draw.text((62, 35), title, fill=ink, font=font(size, True))
    draw.text((64, 100), "Annual tuition for domestic undergraduates (CAD)", fill=muted, font=font(28))
    for step in range(round(top / tick) + 1):
        level = step * tick
        draw.line((left, y(level), right, y(level)), fill="#c6d3cb", width=2)
        draw.text((left - 13, y(level)), f"${level:,.0f}", anchor="rm", fill=muted, font=font(24))
    for year in (first, (first + last) // 2, last):
        if year in (first, last) or first + 1 < year < last - 1:
            draw.text((x(year), bottom + 16), str(year), anchor="mt", fill=muted, font=font(24))
    for year in years:
        px, py = x(year), y(values[year])
        if year - 1 in values:
            draw.line((x(year - 1), y(values[year-1]), px, py), fill=teal, width=6)
        radius = 8 if year == last else 4
        draw.ellipse((px-radius, py-radius, px+radius, py+radius), fill=rust if year == last else teal)
    label = f"{last}/{last + 1}   ${values[last]:,}{status}"
    draw.text((64, 546), label, fill=ink, font=font(32, True))
    draw.text((1140, 601), "Statistics Canada · Table 37-10-0003-01", anchor="rs", fill=muted, font=font(21))
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path, "PNG")
