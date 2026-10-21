"""Generate a container load plan (Excel) for palletized boxes.

Box:        22.68 x 8.62 x 6.22 in, 21.37 lb per box
Pallet:     48 x 40 in, 5.5 in tall, ~45 lb
Containers: 40' HC and 20' dry (internal dims assumed, see Assumptions sheet)

Loading pattern (chosen = max box count):
  Boxes sit on their 22.68" x 6.22" face; layer height = 8.62".
  Per layer: floor(48/22.68) x floor(40/6.22) = 2 x 6 = 12 boxes/pallet layer.
"""

import math
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

# ---------------- Inputs ----------------
BOX = {"L": 22.68, "W": 8.62, "H": 6.22, "wt": 21.37}       # inches, lb
PALLET = {"L": 48.0, "W": 40.0, "H": 5.5, "wt": 45.0}       # inches, lb
CONTAINERS = {
    "40'HC": {"L": 473.6, "W": 92.5, "H": 105.9, "max_payload_lb": 58450},
    "20'":   {"L": 231.9, "W": 92.5, "H": 94.1,  "max_payload_lb": 47900},
}
LB_TO_MT = 2204.62

# Chosen orientation: box on 22.68 x 6.22 face, layer height 8.62
LAYER = {"along_pallet_L": BOX["L"], "along_pallet_W": BOX["H"], "height": BOX["W"]}
boxes_along_L = math.floor(PALLET["L"] / LAYER["along_pallet_L"])   # 2
boxes_along_W = math.floor(PALLET["W"] / LAYER["along_pallet_W"])   # 6
BOXES_PER_LAYER = boxes_along_L * boxes_along_W                      # 12
LAYER_HEIGHT = LAYER["height"]                                       # 8.62
USED_PALLET_L = boxes_along_L * LAYER["along_pallet_L"]              # 45.36
USED_PALLET_W = boxes_along_W * LAYER["along_pallet_W"]              # 37.32

BOX_VOLUME_FT3 = (BOX["L"] * BOX["W"] * BOX["H"]) / 1728             # 0.704 ft3

# ---------------- Styles ----------------
NAVY   = "1F3864"; BLUE = "2E5E9E"; LIGHT = PatternFill("solid", fgColor="D9E2F3"); LIGHTER = PatternFill("solid", fgColor="EEF3FB")
GREEN  = "375623"; GREEN_LT = PatternFill("solid", fgColor="E2EFDA"); AMBER = "FFF2CC"; RED_LT = "FCE4E4"
THIN = Side(style="thin", color="B0B0B0")
BORDER = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)
TITLE_F  = Font(name="Calibri", size=16, bold=True, color=NAVY)
SUB_F    = Font(name="Calibri", size=10, italic=True, color="595959")
HDR_F    = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
HDR_FILL = PatternFill("solid", fgColor=BLUE)
SEC_F    = Font(name="Calibri", size=12, bold=True, color=NAVY)
SEC_FILL = PatternFill("solid", fgColor="D9E2F3")
BOLD     = Font(name="Calibri", size=11, bold=True)
NORM     = Font(name="Calibri", size=11)
CENTER   = Alignment(horizontal="center", vertical="center", wrap_text=True)
LEFT     = Alignment(horizontal="left", vertical="center", wrap_text=True)
RIGHT    = Alignment(horizontal="right", vertical="center")
NUM_FMT   = "#,##0.0"
NUM_FMT2  = "#,##0.00"
INT_FMT   = "#,##0"
WT_FMT    = "#,##0.0"

def style_range(ws, cell_range, font=None, fill=None, alignment=None, border=None, num_fmt=None):
    for row in ws[cell_range]:
        for c in row:
            if font: c.font = font
            if fill: c.fill = fill
            if alignment: c.alignment = alignment
            if border: c.border = border
            if num_fmt: c.number_format = num_fmt

def put(ws, addr, value, font=NORM, fill=None, align=LEFT, border=BORDER, num_fmt=None):
    c = ws[addr]; c.value = value; c.font = font
    if fill: c.fill = fill
    c.alignment = align
    if border: c.border = border
    if num_fmt: c.number_format = num_fmt
    return c

def calc(container):
    L, W, H = CONTAINERS[container]["L"], CONTAINERS[container]["W"], CONTAINERS[container]["H"]
    pallets_along_L = math.floor(L / PALLET["L"])     # pallet 48" along container length
    pallets_across_W = math.floor(W / PALLET["W"])    # pallet 40" across container width
    pallets = pallets_along_L * pallets_across_W
    max_layers = math.floor((H - PALLET["H"]) / LAYER_HEIGHT)
    boxes_per_pallet = max_layers * BOXES_PER_LAYER
    total_boxes = pallets * boxes_per_pallet
    box_wt = total_boxes * BOX["wt"]
    pallet_wt = pallets * PALLET["wt"]
    gross = box_wt + pallet_wt
    stack_h = PALLET["H"] + max_layers * LAYER_HEIGHT
    used_L = pallets_along_L * PALLET["L"]
    used_W = pallets_across_W * PALLET["W"]
    floor_util = (used_L * used_W) / (L * W) * 100
    cargo_vol = total_boxes * BOX_VOLUME_FT3
    cap_vol = (L / 12) * (W / 12) * (H / 12)
    vol_util = cargo_vol / cap_vol * 100
    return dict(
        pallets_along_L=pallets_along_L, pallets_across_W=pallets_across_W,
        pallets=pallets, max_layers=max_layers, boxes_per_pallet=boxes_per_pallet,
        total_boxes=total_boxes, box_wt=box_wt, pallet_wt=pallet_wt, gross=gross,
        stack_h=stack_h, headroom=H - stack_h, used_L=used_L, used_W=used_W,
        floor_util=floor_util, cargo_vol=cargo_vol, cap_vol=cap_vol, vol_util=vol_util,
    )

wb = Workbook()

# ================= Sheet 1: Summary =================
ws = wb.active; ws.title = "Summary"
ws.sheet_view.showGridLines = False
widths = {"A": 34, "B": 22, "C": 22, "D": 16, "E": 16}
for col, w in widths.items(): ws.column_dimensions[col].width = w

put(ws, "A1", "CONTAINER LOAD PLAN — PALLETIZED BOXES", TITLE_F, border=None)
put(ws, "A2", "Ocean freight load plan for 48\" x 40\" pallets  |  Prepared with internal container dimensions (assumptions on 'Assumptions & Notes' sheet)", SUB_F, border=None)

r = 4
put(ws, f"A{r}", "SHIPMENT INPUTS", SEC_F, SEC_FILL, border=None); r += 1
inputs = [
    ("Box dimensions (L x W x H)", '22.68" x 8.62" x 6.22"'),
    ("Box weight", "21.37 lb per box"),
    ("Box volume", f"{BOX_VOLUME_FT3:.4f} ft³ per box"),
    ("Pallet size", '48" x 40" (GMA-style)'),
    ("Pallet height / weight", "5.5 in / ~45 lb per pallet"),
    ("Loading pattern on pallet", "Box on 22.68\" x 6.22\" face; 12 boxes per layer (2 x 6); layer height 8.62\""),
    ("Containers", "1 x 40' High Cube  |  1 x 20' Dry"),
]
for k, v in inputs:
    put(ws, f"A{r}", k, BOLD, LIGHTER); put(ws, f"B{r}", v, NORM, border=BORDER)
    ws.merge_cells(f"B{r}:E{r}")
    for cc in range(2, 6): ws.cell(row=r, column=cc).border = BORDER
    r += 1

r += 1
put(ws, f"A{r}", "RESULTS — LOAD PLAN COMPARISON", SEC_F, SEC_FILL, border=None); r += 1
c40 = calc("40'HC"); c20 = calc("20'")
hdr = ["Metric", "1 x 40' High Cube", "1 x 20' Dry"]
for i, h in enumerate(hdr):
    put(ws, f"{get_column_letter(1+i)}{r}", h, HDR_F, HDR_FILL, CENTER, BORDER)
r += 1
rows = [
    ("Internal dimensions (L x W x H)", '473.6" x 92.5" x 105.9"', '231.9" x 92.5" x 94.1"', None, None),
    ("Pallet positions (rows x across)", f"{c40['pallets_along_L']} x {c40['pallets_across_W']}", f"{c20['pallets_along_L']} x {c20['pallets_across_W']}", None, None),
    ("Total pallets", c40["pallets"], c20["pallets"], INT_FMT, None),
    ("Boxes per layer per pallet", BOXES_PER_LAYER, BOXES_PER_LAYER, INT_FMT, None),
    ("Layers per pallet", c40["max_layers"], c20["max_layers"], INT_FMT, None),
    ("Boxes per pallet", c40["boxes_per_pallet"], c20["boxes_per_pallet"], INT_FMT, None),
    ("TOTAL BOXES PER CONTAINER", c40["total_boxes"], c20["total_boxes"], INT_FMT, BOLD),
    ("Box weight only", c40["box_wt"], c20["box_wt"], WT_FMT, None),
    ("Pallet weight", c40["pallet_wt"], c20["pallet_wt"], WT_FMT, None),
    ("TOTAL GROSS WEIGHT", c40["gross"], c20["gross"], WT_FMT, BOLD),
    ("Total gross weight (metric tons)", c40["gross"] / LB_TO_MT, c20["gross"] / LB_TO_MT, "#,##0.00", None),
    ("Typical max payload (carry-dependent)", CONTAINERS["40'HC"]["max_payload_lb"], CONTAINERS["20'"]["max_payload_lb"], WT_FMT, None),
    ("Payload utilization", c40["gross"] / CONTAINERS["40'HC"]["max_payload_lb"] * 100, c20["gross"] / CONTAINERS["20'"]["max_payload_lb"] * 100, "0.0%", None),
    ("Loaded stack height (incl. pallet)", c40["stack_h"], c20["stack_h"], NUM_FMT, None),
]
_k40, _k20 = "40'HC", "20'"
rows += [
    ("Internal height / headroom",
     f'{CONTAINERS[_k40]["H"]:.1f}" / {c40["headroom"]:.1f}"',
     f'{CONTAINERS[_k20]["H"]:.1f}" / {c20["headroom"]:.1f}"', None, None),
    ("Floor space utilization", c40["floor_util"], c20["floor_util"], "0.0%", None),
    ("Cargo volume utilization", c40["vol_util"], c20["vol_util"], "0.0%", None),
]
for row in rows:
    label, v1, v2, fmt, fnt = row
    put(ws, f"A{r}", label, fnt or BOLD, LIGHTER if fnt else None)
    put(ws, f"B{r}", v1, fnt or NORM, None, RIGHT if fmt else CENTER, BORDER, fmt)
    put(ws, f"C{r}", v2, fnt or NORM, None, RIGHT if fmt else CENTER, BORDER, fmt)
    ws.merge_cells(f"D{r}:E{r}")
    for cc in (4, 5): ws.cell(row=r, column=cc).border = BORDER
    r += 1

r += 1
put(ws, f"A{r}", "HOW MANY BOXES FIT", SEC_F, SEC_FILL, border=None); r += 1
for line in [
    f"• 40' High Cube: {c40['total_boxes']:,} boxes  ({c40['pallets']} pallets x {c40['max_layers']} layers x {BOXES_PER_LAYER} boxes)  ≈ {c40['box_wt']:,.0f} lb ({c40['box_wt']/LB_TO_MT:,.1f} MT)",
    f"• 20' Dry:       {c20['total_boxes']:,} boxes  ({c20['pallets']} pallets x {c20['max_layers']} layers x {BOXES_PER_LAYER} boxes)  ≈ {c20['box_wt']:,.0f} lb ({c20['box_wt']/LB_TO_MT:,.1f} MT)",
    "• Combined (1 x 40'HC + 1 x 20'): "
    f"{c40['total_boxes'] + c20['total_boxes']:,} boxes ≈ {(c40['box_wt']+c20['box_wt']):,.0f} lb",
]:
    put(ws, f"A{r}", line, NORM, border=None)
    ws.merge_cells(f"A{r}:E{r}"); ws.cell(row=r, column=1).alignment = LEFT
    r += 1

# ================= Sheets 2 & 3: per-container load plan =================
def container_sheet(name, key, c):
    ws = wb.create_sheet(name)
    ws.sheet_view.showGridLines = False
    for col, w in {"A": 10, "B": 16, "C": 14, "D": 14, "E": 14, "F": 14, "G": 14, "H": 10}.items():
        ws.column_dimensions[col].width = w

    put(ws, "A1", name, TITLE_F, border=None)
    put(ws, "A2", f"Palletized boxes on 48\" x 40\" pallets — box 22.68 x 8.62 x 6.22 in, 21.37 lb", SUB_F, border=None)

    r = 4
    put(ws, f"A{r}", "CONTAINER SPECIFICATIONS", SEC_F, SEC_FILL, border=None); r += 1
    specs = [
        ("Internal length / width / height", f'{CONTAINERS[key]["L"]:.1f}" x {CONTAINERS[key]["W"]:.1f}" x {CONTAINERS[key]["H"]:.1f}"'),
        ("Pallet positions", f'{c["pallets_along_L"]} rows along length x {c["pallets_across_W"]} across width = {c["pallets"]} pallets'),
        ("Pallet orientation on container floor", '48" pallet side along container length, 40" side across width'),
        ("Boxes per pallet layer", f"{BOXES_PER_LAYER} (2 boxes along 48\" side x 6 along 40\" side)"),
        ("Layer height", "8.62 in (box standing on 22.68\" x 6.22\" face)"),
        ("Layers per pallet", f"{c['max_layers']}  (stack height {c['stack_h']:.1f} in incl. pallet; headroom {c['headroom']:.1f} in)"),
        ("Boxes per pallet", f"{c['boxes_per_pallet']:,}"),
        ("TOTAL BOXES", f"{c['total_boxes']:,}"),
        ("Total box weight", f"{c['box_wt']:,.1f} lb  ({c['box_wt']/LB_TO_MT:,.2f} MT)"),
        (f"Total pallet weight ({c['pallets']} pallets)", f"{c['pallet_wt']:,.1f} lb"),
        ("TOTAL GROSS WEIGHT", f"{c['gross']:,.1f} lb  ({c['gross']/LB_TO_MT:,.2f} MT)"),
        ("Floor utilization", f"{c['floor_util']:.1f}%  |  Cargo volume utilization: {c['vol_util']:.1f}%"),
    ]
    for k, v in specs:
        bold = k.startswith("TOTAL") or k.startswith("Layers") or k == "Boxes per pallet"
        put(ws, f"A{r}", k, BOLD if bold else NORM, LIGHTER if bold else None)
        ws.merge_cells(f"B{r}:H{r}")
        put(ws, f"B{r}", v, BOLD if bold else NORM, None, LEFT, BORDER)
        for cc in range(3, 9): ws.cell(row=r, column=cc).border = BORDER
        r += 1

    r += 1
    put(ws, f"A{r}", "PALLET MAP (top view of container floor)", SEC_F, SEC_FILL, border=None); r += 1
    # map grid: rows along length, 2 across width
    pallet_no = 1
    map_start = r
    for row_i in range(c["pallets_along_L"]):
        put(ws, f"A{r}", f"Row {row_i+1}", BOLD, LIGHT, CENTER, BORDER)
        for col_j in range(c["pallets_across_W"]):
            col = get_column_letter(2 + col_j)
            cell = f"{col}{r}"
            put(ws, cell,
                f"Pallet {pallet_no}\n{c['boxes_per_pallet']:,} boxes\n{c['max_layers']} layers\n{c['boxes_per_pallet']*BOX['wt']:,.0f} lb",
                NORM, GREEN_LT if pallet_no % 2 else None, CENTER, BORDER)
            ws.merge_cells(f"{col}{r}:{col}{r+1}")
            ws.row_dimensions[r].height = 42
            pallet_no += 1
        r += 2
    put(ws, f"A{r}", "Pallets loaded door-to-front; each pallet identical. Weight shown is boxes only (excl. ~45 lb pallet).", SUB_F, border=None)
    ws.merge_cells(f"A{r}:H{r}")

    r += 2
    put(ws, f"A{r}", "WEIGHT CHECK", SEC_F, SEC_FILL, border=None); r += 1
    for k, v, fmt in [
        ("Gross weight", c["gross"], WT_FMT),
        ("Typical max payload*", CONTAINERS[key]["max_payload_lb"], WT_FMT),
        ("Under payload limit?", "YES" if c["gross"] <= CONTAINERS[key]["max_payload_lb"] else "NO — reduce box count", None),
    ]:
        put(ws, f"A{r}", k, BOLD, LIGHTER)
        put(ws, f"B{r}", v, NORM, None, RIGHT if fmt else CENTER, BORDER, fmt)
        ws.merge_cells(f"C{r}:H{r}")
        for cc in range(3, 9): ws.cell(row=r, column=cc).border = BORDER
        r += 1
    put(ws, f"A{r}", "*Payload limits vary by carrier/shipper-owned container; confirm before booking.", SUB_F, border=None)
    ws.merge_cells(f"A{r}:H{r}")

container_sheet("40'HC Load Plan", "40'HC", c40)
container_sheet("20' Load Plan", "20'", c20)

# ================= Sheet 4: Pallet layer detail =================
ws = wb.create_sheet("Pallet Layer Detail")
ws.sheet_view.showGridLines = False
for col, w in {"A": 10, "B": 13, "C": 13, "D": 13, "E": 13, "F": 13, "G": 13, "H": 13, "I": 14}.items():
    ws.column_dimensions[col].width = w

put(ws, "A1", "PALLET LAYER DETAIL — 48\" x 40\" PALLET", TITLE_F, border=None)
put(ws, "A2", "Single layer: 12 boxes (2 across x 6 deep). Box rests on its 22.68\" x 6.22\" face; layer height = 8.62\".", SUB_F, border=None)

r = 4
put(ws, f"A{r}", "LAYER LAYOUT (top view of one pallet layer)", SEC_F, SEC_FILL, border=None); r += 1
# Diagram: 2 columns (along 48" pallet side) x 6 rows (along 40" pallet side)
# Each box footprint: 22.68" x 6.22"
diag_start = r
for i in range(boxes_along_L):   # columns across 48" side
    col = get_column_letter(2 + i)
    put(ws, f"{col}{r}", f"22.68\"", HDR_F, HDR_FILL, CENTER, BORDER)
put(ws, f"A{r}", "48\" side →", BOLD, LIGHT, RIGHT, BORDER)
r += 1
for j in range(boxes_along_W):
    put(ws, f"A{r}", f"6.22\"", HDR_F, HDR_FILL, CENTER, BORDER)
    for i in range(boxes_along_L):
        col = get_column_letter(2 + i)
        put(ws, f"{col}{r}", "BOX\n21.37 lb", NORM, None, CENTER, BORDER)
        ws.row_dimensions[r].height = 26
    r += 1
put(ws, f"A{r}", "40\" side ↓", BOLD, LIGHT, RIGHT, BORDER)

r += 2
put(ws, f"A{r}", "LAYER SUMMARY", SEC_F, SEC_FILL, border=None); r += 1
layer_rows = [
    ("Boxes per layer", f"{BOXES_PER_LAYER} boxes (2 along 48\" side x 6 along 40\" side)"),
    ("Box footprint on pallet", f"{USED_PALLET_L:.2f}" + '" x ' + f"{USED_PALLET_W:.2f}" + '"'),
    ("Pallet space used", f"{USED_PALLET_L * USED_PALLET_W:,.0f} sq in of 1,920 sq in"),
    ("Unused pallet strips", f"2.64\" along 48\" side  |  2.68\" along 40\" side (too small for another box)"),
    ("Layer height", f"{LAYER_HEIGHT:.2f} in"),
    ("Weight per layer", f"{BOXES_PER_LAYER * BOX['wt']:,.1f} lb"),
]
for k, v in layer_rows:
    put(ws, f"A{r}", k, BOLD, LIGHTER)
    ws.merge_cells(f"B{r}:I{r}")
    put(ws, f"B{r}", v, NORM, None, LEFT, BORDER)
    for cc in range(3, 10): ws.cell(row=r, column=cc).border = BORDER
    r += 1

r += 1
put(ws, f"A{r}", "PALLET STACK (uniform layers)", SEC_F, SEC_FILL, border=None); r += 1
stack_rows = [
    ("40'HC — layers per pallet", f"{c40['max_layers']} layers  →  {c40['boxes_per_pallet']:,} boxes  →  stack {c40['stack_h']:.2f} in (internal height 105.9\", headroom {c40['headroom']:.2f}\")"),
    ("20' — layers per pallet", f"{c20['max_layers']} layers  →  {c20['boxes_per_pallet']:,} boxes  →  stack {c20['stack_h']:.2f} in (internal height 94.1\", headroom {c20['headroom']:.2f}\")"),
    ("Weight per pallet (40'HC)", f"{c40['boxes_per_pallet'] * BOX['wt']:,.1f} lb boxes + ~45 lb pallet ≈ {c40['boxes_per_pallet'] * BOX['wt'] + PALLET['wt']:,.1f} lb"),
    ("Weight per pallet (20')", f"{c20['boxes_per_pallet'] * BOX['wt']:,.1f} lb boxes + ~45 lb pallet ≈ {c20['boxes_per_pallet'] * BOX['wt'] + PALLET['wt']:,.1f} lb"),
    ("Pallet rating note", "120–132 boxes per pallet = 2,564–2,821 lb on the pallet. Verify pallet dynamic load rating (typical GMA pallet ≈ 2,000–2,500 lb dynamic) and use stretch wrap; reduce layers if required."),
]
for k, v in stack_rows:
    put(ws, f"A{r}", k, BOLD, LIGHTER)
    ws.merge_cells(f"B{r}:I{r}")
    put(ws, f"B{r}", v, NORM, None, LEFT, BORDER)
    for cc in range(3, 10): ws.cell(row=r, column=cc).border = BORDER
    r += 1

# ================= Sheet 5: Assumptions & Notes =================
ws = wb.create_sheet("Assumptions & Notes")
ws.sheet_view.showGridLines = False
ws.column_dimensions["A"].width = 34; ws.column_dimensions["B"].width = 100
put(ws, "A1", "ASSUMPTIONS & NOTES", TITLE_F, border=None)
notes = [
    ("Container internal dimensions", "40'HC: 473.6\" L x 92.5\" W x 105.9\" H   |   20': 231.9\" L x 92.5\" W x 94.1\" H. Actual dimensions vary by carrier/container age — confirm before booking."),
    ("Pallet", "48\" x 40\" GMA-style pallet, 5.5 in tall, ~45 lb. Pallet positions assume no overhang and straight (non-turned) loading."),
    ("Loading pattern", "Best single-orientation grid pattern evaluated: boxes on 22.68\" x 6.22\" face, 8.62\" layer height, 12 boxes per layer. Other orientations tested (flat: 8/layer; tall stack: 30/layer but only 3–4 layers) gave fewer boxes per container."),
    ("Layer count", "Set by internal height minus pallet height, divided by layer height (8.62\"), rounded down. No partial/extra layer added on top of the stack."),
    ("Weight", "Box weight 21.37 lb each. Gross weight = boxes + pallets (~45 lb each). Excludes dunnage, blocking/bracing, and container tare."),
    ("Payload limits", "Typical maximum payloads shown are carrier-dependent (approx. 58,450 lb for 40'HC; 47,900 lb for 20'). Both plans are under typical limits — verify with your carrier."),
    ("Pallet load rating", "A fully loaded pallet carries ~2,564–2,821 lb of boxes. Confirm the pallet's dynamic/static load rating; use stretch wrap and corner/edge protection. Reduce layers per pallet if the rating is lower."),
    ("Stowage", "Load pallets tight against each other and the container walls; use dunnage in gaps. Weight should be distributed evenly across the container floor (avoid concentrating weight at the doors)."),
    ("Door clearance", "Keep final stack at least ~2–3 in below the container header/roof bow for door operation; the 20' plan leaves ~2.4 in headroom — verify with actual container interior height."),
    ("Volumetric note", "Box air space means cube utilization (~58–62%) is below floor/weight limits; this is normal for cartonized cargo."),
    ("Disclaimer", "This is a planning estimate, not a loading certificate. Final stow must be confirmed by the warehouse/load master against the actual container and pallet specifications."),
]
r = 3
for k, v in notes:
    put(ws, f"A{r}", k, BOLD, LIGHTER)
    put(ws, f"B{r}", v, NORM, None, LEFT, BORDER)
    ws.row_dimensions[r].height = max(30, 14 * (len(v) // 95 + 1))
    r += 1

out = "Container_Load_Plan.xlsx"
wb.save(out)
print("Saved", out)
for name, c in [("40'HC", c40), ("20'", c20)]:
    print(f"{name}: {c['pallets']} pallets, {c['max_layers']} layers/pallet, {c['boxes_per_pallet']} boxes/pallet, "
          f"{c['total_boxes']:,} boxes, {c['gross']:,.1f} lb gross, stack {c['stack_h']:.2f}\", headroom {c['headroom']:.2f}\"")
