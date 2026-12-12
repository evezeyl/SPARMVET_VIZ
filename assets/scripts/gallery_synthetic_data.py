#!/usr/bin/env python3
"""Regenerate the synthetic data files of ten Gallery examples.

WHY: the data of these examples is invented, and a file that cannot be made again
from git cannot be defended (same data and recipe must give the same picture). This
script is the one place that makes them. Every random file uses a fixed seed; the
small tables are written out here as they are (they are invented values, not draws).

Files made (one example_data.tsv for each example):
  area_simple, dumbbell, ecdf, freqpoly: fixed invented tables. tile_simple: the 100
      invented isolates (the recipe takes the mean of each species and class).
  boxplot_faceted, violin_faceted: 20 values per species x class cell (320 rows), seeded.
  heatmap_correlation: a correlation matrix computed from 200 invented isolates (seed
      20261201, 4 MIC variables with a fixed target correlation), rounded to 2 decimals.
  point_simple, point_faceted: 100 invented isolates (seed 20261203); date is the day
      of the invented isolate, from 1 January 2024 on (the same draws as before: the
      date is 1 January 2024 plus the drawn day number).

Usage:
  ./.venv/bin/python assets/scripts/gallery_synthetic_data.py --out tmpAI/gallery_data_check
  ./.venv/bin/python assets/scripts/gallery_synthetic_data.py --out assets/gallery_data --only ecdf

--out    folder that holds one sub-folder per example (default: assets/gallery_data, so
         running it without options rewrites the committed files; with identical content
         nothing changes). The sub-folder of an example must exist.
--only   make only the named example(s); repeatable (default: all ten).
--list   print the example names and stop.
"""
import argparse
import datetime
import pathlib
import sys

import numpy as np

START = datetime.date(2024, 1, 1)
SPECIES = ["E. coli", "K. pneumoniae", "P. aeruginosa", "S. aureus"]
CLASSES = ["Aminoglycoside", "Beta-lactam", "Fluoroquinolone", "Tetracycline"]

AREA_SIMPLE = """\
year	cumulative_resistant
2018	41
2019	85
2020	125
2021	177
2022	226
2023	284
2024	345
"""
DUMBBELL = """\
species	year_label	resistance_rate
E. coli	2015	12.3
E. coli	2023	27.2
K. pneumoniae	2015	8.5
K. pneumoniae	2023	23.9
S. aureus	2015	22.1
S. aureus	2023	31.5
E. faecalis	2015	18.4
E. faecalis	2023	35.8
P. aeruginosa	2015	15.6
P. aeruginosa	2023	29.4
A. baumannii	2015	28.3
A. baumannii	2023	47.6
"""
ECDF = """\
species	mic_value
E. coli	0.125
E. coli	0.250
E. coli	0.250
E. coli	0.500
E. coli	0.500
E. coli	1.000
E. coli	2.000
E. coli	4.000
E. coli	8.000
E. coli	16.000
K. pneumoniae	0.500
K. pneumoniae	1.000
K. pneumoniae	1.000
K. pneumoniae	2.000
K. pneumoniae	4.000
K. pneumoniae	8.000
K. pneumoniae	8.000
K. pneumoniae	16.000
K. pneumoniae	32.000
K. pneumoniae	64.000
S. aureus	0.062
S. aureus	0.125
S. aureus	0.250
S. aureus	0.250
S. aureus	0.500
S. aureus	0.500
S. aureus	1.000
S. aureus	1.000
S. aureus	2.000
S. aureus	4.000
"""
FREQPOLY = """\
species	mic_value
E. coli	0.25
E. coli	0.25
E. coli	0.50
E. coli	0.50
E. coli	0.50
E. coli	1.00
E. coli	1.00
E. coli	1.00
E. coli	2.00
E. coli	2.00
E. coli	4.00
E. coli	4.00
E. coli	8.00
E. coli	8.00
E. coli	16.00
K. pneumoniae	1.00
K. pneumoniae	1.00
K. pneumoniae	2.00
K. pneumoniae	2.00
K. pneumoniae	4.00
K. pneumoniae	4.00
K. pneumoniae	4.00
K. pneumoniae	8.00
K. pneumoniae	8.00
K. pneumoniae	16.00
K. pneumoniae	16.00
K. pneumoniae	32.00
K. pneumoniae	32.00
K. pneumoniae	64.00
K. pneumoniae	64.00
S. aureus	0.12
S. aureus	0.12
S. aureus	0.25
S. aureus	0.25
S. aureus	0.25
S. aureus	0.50
S. aureus	0.50
S. aureus	0.50
S. aureus	1.00
S. aureus	1.00
S. aureus	2.00
S. aureus	2.00
S. aureus	2.00
S. aureus	4.00
S. aureus	8.00
"""
TILE_SIMPLE = """\
id	species	amr_class	growth_index
REC_000	E. coli	Fluoroquinolone	42.20879229873085
REC_001	K. pneumoniae	Tetracycline	50.70930566391755
REC_002	S. aureus	Aminoglycoside	42.64220771637694
REC_003	S. aureus	Tetracycline	1.471932357547468
REC_004	P. aeruginosa	Tetracycline	82.66913025821876
REC_005	S. aureus	Tetracycline	39.79466188035825
REC_006	E. coli	Aminoglycoside	69.52686929900273
REC_007	E. coli	Tetracycline	54.64729729003514
REC_008	S. aureus	Fluoroquinolone	23.990972112082638
REC_009	E. coli	Tetracycline	22.0841695238482
REC_010	P. aeruginosa	Fluoroquinolone	77.87147003360286
REC_011	E. coli	Fluoroquinolone	68.94808639329307
REC_012	K. pneumoniae	Fluoroquinolone	120.21436809707762
REC_013	E. coli	Aminoglycoside	125.43646164413201
REC_014	P. aeruginosa	Fluoroquinolone	51.06723354959917
REC_015	E. coli	Fluoroquinolone	56.52739557384333
REC_016	K. pneumoniae	Aminoglycoside	111.41455622383613
REC_017	P. aeruginosa	Tetracycline	24.536978531843825
REC_018	K. pneumoniae	Beta-lactam	13.196929640105239
REC_019	E. coli	Aminoglycoside	65.15298654063635
REC_020	S. aureus	Aminoglycoside	55.50229139650819
REC_021	E. coli	Aminoglycoside	12.520163163895136
REC_022	P. aeruginosa	Fluoroquinolone	5.790506795107711
REC_023	K. pneumoniae	Tetracycline	32.64219444370994
REC_024	K. pneumoniae	Aminoglycoside	35.92962780293182
REC_025	E. coli	Tetracycline	1.5984216933658835
REC_026	E. coli	Aminoglycoside	45.91695567209976
REC_027	E. coli	Tetracycline	115.38651664832143
REC_028	K. pneumoniae	Fluoroquinolone	96.19013529032796
REC_029	P. aeruginosa	Fluoroquinolone	25.698954624460644
REC_030	S. aureus	Fluoroquinolone	59.01927166379293
REC_031	S. aureus	Tetracycline	96.68174574492376
REC_032	K. pneumoniae	Fluoroquinolone	124.49156677759946
REC_033	P. aeruginosa	Tetracycline	119.69129962088677
REC_034	K. pneumoniae	Tetracycline	63.24065297135231
REC_035	K. pneumoniae	Fluoroquinolone	50.7800122406124
REC_036	E. coli	Tetracycline	88.13591731999094
REC_037	K. pneumoniae	Fluoroquinolone	116.80823968179467
REC_038	E. coli	Tetracycline	37.30525966320291
REC_039	E. coli	Aminoglycoside	41.5129605872968
REC_040	E. coli	Aminoglycoside	91.12645320130525
REC_041	P. aeruginosa	Aminoglycoside	114.34101361074613
REC_042	P. aeruginosa	Tetracycline	52.58482406743954
REC_043	P. aeruginosa	Beta-lactam	69.96942257464221
REC_044	S. aureus	Tetracycline	87.98983824495275
REC_045	E. coli	Aminoglycoside	72.0479513161962
REC_046	S. aureus	Tetracycline	34.83758177128795
REC_047	E. coli	Fluoroquinolone	93.59365151924992
REC_048	P. aeruginosa	Aminoglycoside	37.88317863673731
REC_049	K. pneumoniae	Aminoglycoside	13.945788843083404
REC_050	K. pneumoniae	Fluoroquinolone	27.0407430042821
REC_051	S. aureus	Beta-lactam	12.012583989445513
REC_052	P. aeruginosa	Tetracycline	111.34171638140839
REC_053	E. coli	Aminoglycoside	18.99877277051667
REC_054	K. pneumoniae	Aminoglycoside	46.58324575318286
REC_055	E. coli	Tetracycline	109.11161841114385
REC_056	P. aeruginosa	Beta-lactam	61.99262586633597
REC_057	K. pneumoniae	Aminoglycoside	0.6765016291604833
REC_058	K. pneumoniae	Fluoroquinolone	117.14266306811948
REC_059	S. aureus	Fluoroquinolone	84.89681836626372
REC_060	K. pneumoniae	Beta-lactam	89.21913867881719
REC_061	E. coli	Aminoglycoside	42.517427859222074
REC_062	S. aureus	Beta-lactam	113.4548235657761
REC_063	E. coli	Aminoglycoside	34.89197740215523
REC_064	E. coli	Beta-lactam	44.8126915216439
REC_065	S. aureus	Beta-lactam	77.01633741580542
REC_066	E. coli	Tetracycline	14.346046050926084
REC_067	S. aureus	Aminoglycoside	80.83700605503608
REC_068	K. pneumoniae	Fluoroquinolone	57.51122844386584
REC_069	E. coli	Tetracycline	90.59622042917513
REC_070	S. aureus	Aminoglycoside	123.36294544460794
REC_071	P. aeruginosa	Fluoroquinolone	5.363846348061199
REC_072	E. coli	Beta-lactam	93.8889683215585
REC_073	P. aeruginosa	Aminoglycoside	103.88608272558619
REC_074	E. coli	Aminoglycoside	10.215930541870282
REC_075	K. pneumoniae	Fluoroquinolone	26.04385927269923
REC_076	K. pneumoniae	Aminoglycoside	1.4023994004910525
REC_077	K. pneumoniae	Beta-lactam	8.521344027102403
REC_078	S. aureus	Aminoglycoside	74.49135995472942
REC_079	S. aureus	Beta-lactam	120.94033448302676
REC_080	K. pneumoniae	Aminoglycoside	85.45196629525009
REC_081	P. aeruginosa	Tetracycline	112.43582800705644
REC_082	P. aeruginosa	Fluoroquinolone	122.88556563569311
REC_083	K. pneumoniae	Beta-lactam	43.265639036129066
REC_084	K. pneumoniae	Beta-lactam	53.50244265564367
REC_085	E. coli	Fluoroquinolone	59.446013101829315
REC_086	E. coli	Aminoglycoside	27.209660740411564
REC_087	K. pneumoniae	Fluoroquinolone	11.453103871504494
REC_088	S. aureus	Aminoglycoside	70.61091982895461
REC_089	E. coli	Fluoroquinolone	6.272074383559011
REC_090	E. coli	Beta-lactam	73.51782994976675
REC_091	E. coli	Tetracycline	31.21862148655297
REC_092	S. aureus	Aminoglycoside	54.88585634421166
REC_093	P. aeruginosa	Fluoroquinolone	120.15479950628611
REC_094	S. aureus	Aminoglycoside	25.004151373940356
REC_095	S. aureus	Tetracycline	75.39871626789994
REC_096	E. coli	Fluoroquinolone	88.37290878772676
REC_097	P. aeruginosa	Aminoglycoside	17.483579086791668
REC_098	P. aeruginosa	Fluoroquinolone	39.03965720214497
REC_099	K. pneumoniae	Fluoroquinolone	127.62390347048888
"""


def _cells(seed, centre, sd, col_order):
    rng = np.random.default_rng(seed)
    rows = []
    for si, s in enumerate(SPECIES):
        for ci, c in enumerate(CLASSES):
            vals = np.clip(rng.normal(centre(si, ci), sd, 20), 2, 127)
            rows += [{"species": s, "amr_class": c, "mic_value": round(float(v), 2)} for v in vals]
    order = rng.permutation(len(rows))
    lines = ["\t".join(["id"] + col_order)]
    lines += [f"REC_{i:03d}\t" + "\t".join(str(rows[j][c]) for c in col_order) for i, j in enumerate(order)]
    return "\n".join(lines) + "\n"


def boxplot_faceted():
    return _cells(20261201, lambda si, ci: 25 + 12 * si + 8 * ci, 10, ["amr_class", "mic_value", "species"])


def violin_faceted():
    return _cells(20261202, lambda si, ci: 20 + 10 * si + 12 * ci, 12, ["species", "mic_value", "amr_class"])


def heatmap_correlation():
    rng = np.random.default_rng(20261201)
    target = np.array([[1.0, 0.8, 0.4, -0.1], [0.8, 1.0, 0.5, 0.0], [0.4, 0.5, 1.0, 0.3], [-0.1, 0.0, 0.3, 1.0]])
    x = rng.multivariate_normal(np.zeros(4), target, size=200)
    r = np.corrcoef(x, rowvar=False)
    r = np.round((r + r.T) / 2, 2)
    np.fill_diagonal(r, 1.0)
    if not (np.allclose(r, r.T) and np.linalg.eigvalsh(r).min() > 0):
        raise ValueError("the matrix is not a valid correlation matrix")
    names = ["MIC_A", "MIC_B", "MIC_C", "MIC_D"]
    lines = ["id\tvar1\tvar2\tcorrelation"]
    lines += [f"CORR\t{names[i]}\t{names[j]}\t{r[i, j]:.2f}" for i in range(4) for j in range(4)]
    return "\n".join(lines) + "\n"


def _isolates(with_class):
    rng = np.random.default_rng(20261203)
    lines = ["id\tdate\tgrowth_index\tspecies" + ("\tamr_class" if with_class else "")]
    for i in range(100):
        date = START + datetime.timedelta(days=int(rng.integers(0, 400)))
        gi = round(float(rng.uniform(0, 100)), 2)
        sp = SPECIES[int(rng.integers(0, 4))]
        cl = CLASSES[int(rng.integers(0, 4))]
        lines.append(f"REC_{i:03d}\t{date.isoformat()}\t{gi}\t{sp}" + (f"\t{cl}" if with_class else ""))
    return "\n".join(lines) + "\n"


MAKERS = {
    "area_simple": lambda: AREA_SIMPLE,
    "boxplot_faceted": boxplot_faceted,
    "violin_faceted": violin_faceted,
    "heatmap_correlation": heatmap_correlation,
    "tile_simple": lambda: TILE_SIMPLE,
    "dumbbell": lambda: DUMBBELL,
    "ecdf": lambda: ECDF,
    "freqpoly": lambda: FREQPOLY,
    "point_simple": lambda: _isolates(False),
    "point_faceted": lambda: _isolates(True),
}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default="assets/gallery_data", help="folder with one sub-folder per example (default: assets/gallery_data)")
    ap.add_argument("--only", action="append", choices=sorted(MAKERS), help="make only this example (repeatable)")
    ap.add_argument("--list", action="store_true", help="print the example names and stop")
    a = ap.parse_args(argv)
    if a.list:
        print("\n".join(MAKERS))
        return 0
    out = pathlib.Path(a.out)
    for name in a.only or list(MAKERS):
        folder = out / name
        if not folder.is_dir():
            print(f"Missing folder: {folder}", file=sys.stderr)
            return 1
        (folder / "example_data.tsv").write_text(MAKERS[name](), newline="", encoding="utf-8")
        print(f"wrote {folder / 'example_data.tsv'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
