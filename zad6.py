import csv
import math
import webbrowser
from pathlib import Path


def gauss(x: float, c: float, sigma: float) -> float:
    return math.exp(-0.5 * ((x - c) / sigma) ** 2)


def fuzzify_moisture(m: float, w: float = 1.5) -> dict[str, float]:
    return {
        "sucha": w * gauss(m, 15.0, 14.0),
        "optymalna": w * gauss(m, 50.0, 15.0),
        "wilgotna": w * gauss(m, 85.0, 14.0),
    }


def fuzzify_temp(t: float, w: float = 1.0) -> dict[str, float]:
    return {
        "niska": w * gauss(t, 12.0, 6.0),
        "umiarkowana": w * gauss(t, 24.0, 5.0),
        "wysoka": w * gauss(t, 36.0, 6.0),
    }


def fuzzify_sun(s: float, w: float = 0.7) -> dict[str, float]:
    return {
        "niskie": w * gauss(s, 150.0, 140.0),
        "srednie": w * gauss(s, 500.0, 160.0),
        "wysokie": w * gauss(s, 850.0, 140.0),
    }


OUTPUT_CENTERS = {
    "brak": (0.0, 10.0),
    "male": (30.0, 12.0),
    "srednie": (60.0, 12.0),
    "duze": (90.0, 12.0),
}

RULES = [
    ("wilgotna", "niska", "niskie", "brak"),
    ("wilgotna", "umiarkowana", "niskie", "brak"),
    ("wilgotna", "wysoka", "wysokie", "male"),
    ("wilgotna", "umiarkowana", "wysokie", "brak"),
    ("optymalna", "niska", "niskie", "brak"),
    ("optymalna", "niska", "srednie", "male"),
    ("optymalna", "umiarkowana", "niskie", "male"),
    ("optymalna", "umiarkowana", "srednie", "male"),
    ("optymalna", "umiarkowana", "wysokie", "srednie"),
    ("optymalna", "wysoka", "srednie", "srednie"),
    ("optymalna", "wysoka", "wysokie", "duze"),
    ("sucha", "niska", "niskie", "srednie"),
    ("sucha", "niska", "srednie", "srednie"),
    ("sucha", "niska", "wysokie", "duze"),
    ("sucha", "umiarkowana", "niskie", "srednie"),
    ("sucha", "umiarkowana", "srednie", "duze"),
    ("sucha", "umiarkowana", "wysokie", "duze"),
    ("sucha", "wysoka", "niskie", "duze"),
    ("sucha", "wysoka", "srednie", "duze"),
    ("sucha", "wysoka", "wysokie", "duze"),
]

U_GRID = [i * 0.5 for i in range(201)]  # 0.0 .. 100.0 co 0.5
OUTPUT_MFS = {
    k: [gauss(u, c, s) for u in U_GRID]
    for k, (c, s) in OUTPUT_CENTERS.items()
}


def infer_irrigation(moisture: float, temp: float, sun: float) -> float:
    fm = fuzzify_moisture(moisture)
    ft = fuzzify_temp(temp)
    fs = fuzzify_sun(sun)

    aggregated = [0.0] * len(U_GRID)
    for m_lbl, t_lbl, s_lbl, out_lbl in RULES:
        firing = min(fm[m_lbl], ft[t_lbl], fs[s_lbl])
        mf = OUTPUT_MFS[out_lbl]
        for idx, val in enumerate(mf):
            clipped = min(firing, val)
            if clipped > aggregated[idx]:
                aggregated[idx] = clipped

    denom = sum(aggregated)
    if denom == 0.0:
        return 0.0
    return sum(u * mu for u, mu in zip(U_GRID, aggregated)) / denom


def linspace(start: float, stop: float, n: int) -> list[float]:
    step = (stop - start) / (n - 1)
    return [start + i * step for i in range(n)]


m_vals = linspace(0.0, 100.0, 21)
t_vals = linspace(5.0, 45.0, 21)
sun_levels = [150.0, 500.0, 850.0]

rows = []
surfaces = {}
for s_val in sun_levels:
    z_grid = []
    for t in t_vals:
        row_z = []
        for m in m_vals:
            u_val = round(infer_irrigation(m, t, s_val), 2)
            row_z.append(u_val)
            rows.append((s_val, m, t, u_val))
        z_grid.append(row_z)
    surfaces[s_val] = z_grid

out_dir = Path(__file__).resolve().parent
csv_path = out_dir / "siatka_3d.csv"
with csv_path.open("w", newline="", encoding="utf-8") as f:
    writer = csv.writer(f)
    writer.writerow(["sun_Wm2", "moisture_pct", "temp_C", "irrigation_pct"])
    writer.writerows(rows)

html_path = out_dir / "wykres_3d.html"
html_content = f"""<!doctype html>
<html lang="pl">
<head>
  <meta charset="utf-8" />
  <title>Charakterystyka 3D sterownika rozmytego</title>
  <script src="https://cdn.plot.ly/plotly-2.35.2.min.js"></script>
  <style>
    body {{ font-family: sans-serif; margin: 0; display: grid; grid-template-columns: repeat(3, 1fr); gap: 8px; }}
    .plot {{ height: 95vh; }}
  </style>
</head>
<body>
  <div id="p1" class="plot"></div>
  <div id="p2" class="plot"></div>
  <div id="p3" class="plot"></div>
  <script>
    const x = {m_vals};
    const y = {t_vals};
    const configs = [
      ["p1", {surfaces[150.0]}, "Słońce = 150 W/m²"],
      ["p2", {surfaces[500.0]}, "Słońce = 500 W/m²"],
      ["p3", {surfaces[850.0]}, "Słońce = 850 W/m²"]
    ];
    for (const [id, z, title] of configs) {{
      Plotly.newPlot(id, [{{
        type: "surface",
        x: x,
        y: y,
        z: z,
        colorscale: "Viridis",
        cmin: 0,
        cmax: 100
      }}], {{
        title: title,
        scene: {{
          xaxis: {{ title: "Wilgotność [%]" }},
          yaxis: {{ title: "Temp. [°C]" }},
          zaxis: {{ title: "Nawadnianie [%]", range: [0, 100] }}
        }}
      }});
    }}
  </script>
</body>
</html>
"""
html_path.write_text(html_content, encoding="utf-8")
webbrowser.open(html_path.as_uri())
print(f"Zapisano: {csv_path} oraz {html_path}")
