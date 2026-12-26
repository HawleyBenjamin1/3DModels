"""Engineer's bench vice, 100 mm jaw (build123d-mcp part library component).

Built during the bench-vice pilot (runs/bench-vice/); dimensions cite
research.md sources S1-S11 (Record No. 3 pattern, Bahco RS PRO datasheets,
ISO 2904 trapezoidal thread). Validated closed and fully open with zero
interference between all mating pairs - see runs/bench-vice/validation.md.
Requires bd_warehouse. Returns a Compound of 5 shape groups / 6 solids:
body (bed + fixed jaw casting + guide bars + anvil), slide, two serrated
jaw plates, and the Tr16x4 lead screw with tommy handle.

Datum: fixed-jaw casting back face x=0, clamping plane x=40, opening +x,
spindle axis (y=0, z=110). Internal thread in the slide is not modelled
(documented simplification); thread is single-start (Record uses two-start).
"""
PART_INFO = {
    "description": "100 mm jaw engineer's bench vice, Tr16x4 lead screw, Record No. 3 pattern",
    "tags": ["vice", "clamp", "bench", "trapezoidal", "assembly"],
    "parameters": {
        "jaw_opening": {
            "type": "number",
            "default": 120.0,
            "description": "maximum jaw opening in mm; scales bed/guide-bar length",
        },
        "jaw_width": {
            "type": "number",
            "default": 100.0,
            "description": "jaw / jaw-plate width in mm",
        },
    },
}

from build123d import *
from bd_warehouse.thread import MetricTrapezoidalThread


def make(jaw_opening=120.0, jaw_width=100.0):
    JAW_H, PLATE_T, BASE_W, BASE_H, STEP_H = 65.0, 12.0, 150.0, 20.0, 8.0
    BAR_W, BAR_H, BAR_SP, FJ_T, Z_AX = 18.0, 40.0, 90.0, 28.0, 110.0
    CLR = 0.08  # way clearance per side (S11)
    bedx0, barx0, cl0 = -75.0, -40.0, 52.0  # cl0 = closed slide face datum
    barx1 = cl0 + jaw_opening + 45.0  # keep 45 mm skirt support at full open
    bedx1 = barx1 + 5.0

    # ---- cast body: bed + step + fixed jaw casting + boss + bars + anvil ----
    bed = Box(bedx1 - bedx0, BASE_W, BASE_H,
              align=(Align.MAX, Align.CENTER, Align.MIN)).move(Location((bedx1, 0, 0)))
    step = Box(bedx1 - bedx0 - 30, BASE_W - 20, STEP_H,
               align=(Align.MAX, Align.CENTER, Align.MIN)).move(Location((bedx1 - 15, 0, BASE_H)))
    jawc = Box(FJ_T, jaw_width, 113,
               align=(Align.MIN, Align.CENTER, Align.MIN)).move(Location((0, 0, 32)))
    boss = Cylinder(17.0, FJ_T, align=(Align.CENTER, Align.CENTER, Align.MIN)
                    ).rotate(Axis.Y, 90).move(Location((0, 0, Z_AX)))
    barL = Box(barx1 - barx0, BAR_W, BAR_H,
               align=(Align.MAX, Align.CENTER, Align.MIN)).move(Location((barx1, -BAR_SP / 2, BASE_H + STEP_H)))
    barR = Box(barx1 - barx0, BAR_W, BAR_H,
               align=(Align.MAX, Align.CENTER, Align.MIN)).move(Location((barx1, BAR_SP / 2, BASE_H + STEP_H)))
    anvil = Box(20, 60, 54, align=(Align.MAX, Align.CENTER, Align.MIN)).move(Location((-55, 0, 18)))  # rooted 2 mm into bed
    body = bed + step + jawc + boss + barL + barR + anvil
    for hx in (-45.0, barx1 - 47.0):  # mounting holes (S4: F = 11 mm)
        for hy in (-30.0, 30.0):
            body -= Cylinder(5.5, 40, align=(Align.CENTER, Align.CENTER, Align.MIN)
                             ).move(Location((hx, hy, -5)))
    body -= Cylinder(8.4, FJ_T + 8, align=(Align.CENTER, Align.CENTER, Align.MIN)
                     ).rotate(Axis.Y, 90).move(Location((-4, 0, Z_AX)))  # spindle bore

    # ---- slide: block + outer-guideway skirts, bore for screw ----
    skirt_w = BASE_W / 2 - (BAR_SP / 2 + BAR_W / 2 + CLR)
    blk = Box(60, BASE_W, JAW_H, align=(Align.MIN, Align.CENTER, Align.MIN)).move(Location((cl0, 0, 68)))
    skR = Box(60, skirt_w, 18, align=(Align.MIN, Align.MIN, Align.MIN)
              ).move(Location((cl0, BAR_SP / 2 + BAR_W / 2 + CLR, 50)))
    skL = Box(60, skirt_w, 18, align=(Align.MIN, Align.MIN, Align.MIN)).move(Location((cl0, -BASE_W / 2, 50)))
    slide = blk + skR + skL
    slide -= Cylinder(8.4, 84, align=(Align.CENTER, Align.CENTER, Align.MIN)
                      ).rotate(Axis.Y, 90).move(Location((cl0 - 12, 0, Z_AX)))

    # ---- serrated jaw plates (cross-hatch 4 mm pitch x 1 mm deep, S6) ----
    def plate_at(x0):
        p = Box(PLATE_T, jaw_width, JAW_H,
                align=(Align.MIN, Align.CENTER, Align.MIN)).move(Location((x0, 0, 118)))
        cuts = [Box(3, 2.0, JAW_H + 1, align=(Align.CENTER, Align.CENTER, Align.MIN)
                    ).move(Location((x0 + PLATE_T, i * 4.0, 117.5))) for i in range(-11, 12)]
        cuts += [Box(3, jaw_width + 1, 2.0, align=(Align.CENTER, Align.CENTER, Align.MIN)
                     ).move(Location((x0 + PLATE_T, 0, zz - 1))) for zz in range(120, 182, 4)]
        for c in cuts:
            p = p - c
        return p

    pf = plate_at(28.0)
    pm = plate_at(40.0)

    # ---- lead screw: ISO 2904 Tr16x4, chamfered, + tommy handle (S5: 164 mm) ----
    thr = MetricTrapezoidalThread(size="16x4", length=bedx1 - 52.0, external=True,
                                  interference=0.2, end_finishes=("chamfer", "chamfer"),
                                  align=(Align.CENTER, Align.CENTER, Align.MIN))
    thr = thr.rotate(Axis.Y, 90).move(Location((52, 0, Z_AX)))

    def cylx(r_, h, x0):
        return Cylinder(r_, h, align=(Align.CENTER, Align.CENTER, Align.MIN)
                        ).rotate(Axis.Y, 90).move(Location((x0, 0, Z_AX)))

    def cily(r_, h, y0, x=0.0):
        return Cylinder(r_, h, align=(Align.CENTER, Align.CENTER, Align.MIN)
                        ).rotate(Axis.X, -90).move(Location((x, y0, Z_AX)))

    sp = thr + cylx(8.0, 84.0, -32.0) + cylx(13.0, 12.0, -12.0) + cylx(11.0, 16.0, -28.0)
    sp += cily(6.0, 116.0, -58.0, x=-20.0) + cily(10.5, 24.0, 58.0, x=-20.0) + cily(10.5, 24.0, -82.0, x=-20.0)

    return Compound([body, slide, pf, pm, sp], label="bench_vice")
