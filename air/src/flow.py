"""Write and run OpenFOAM cases: one mesh, one steady solve per wind direction, then the exhaust on top.

Wind: simpleFoam, steady RANS, k-epsilon, neutral atmospheric boundary layer. Trees: atmPlantCanopyUSource and atmPlantCanopyTurbSource.
Exhaust: src/foam/exhaustFoam, passive transport on the finished flow.
"""
import json, shutil, subprocess, time
from pathlib import Path
import numpy as np
ROOT = Path(__file__).parents[1]; BUILD = ROOT / "build"; RANKS = 8
KAPPA, CMU = .41, .09
HEAD = "FoamFile { version 2.0; format ascii; class %s; object %s; }\n"
vec = lambda v: "(" + " ".join(f"{x:.6g}" for x in v) + ")"


def sh(folder, cmd):
    r = subprocess.run([str(ROOT / "src/foam.sh"), str(Path(folder).relative_to(ROOT)), cmd], capture_output=True, text=True)
    if r.returncode: raise RuntimeError(f"{folder}: {cmd}\n{r.stdout[-3000:]}\n{r.stderr[-2000:]}")
    return r.stdout


def put(case, name, text, kind="dictionary"):
    f = Path(case) / name; f.parent.mkdir(parents=True, exist_ok=True); f.write_text(HEAD % (kind, f.name) + text)


def controls(case, app="simpleFoam", end=600, every=None, turb="kEpsilon", C=None):
    put(case, "system/controlDict", f"application {app}; startFrom latestTime; startTime 0; stopAt endTime; endTime {end}; deltaT 1; writeControl timeStep; writeInterval {every or end}; purgeWrite 0; writeFormat binary; writePrecision 8; timeFormat general; runTimeModifiable false;\nlibs (atmosphericModels);\n")
    put(case, "system/fvSchemes", """ddtSchemes { default steadyState; } gradSchemes { default Gauss linear; grad(U) cellLimited Gauss linear 1; }
divSchemes { default none; div(phi,U) bounded Gauss linearUpwind grad(U); div(phi,k) bounded Gauss limitedLinear 1; div(phi,epsilon) bounded Gauss limitedLinear 1; div(phi,c) Gauss limitedLinear 1; div(phi,d) Gauss upwind; div((nuEff*dev2(T(grad(U))))) Gauss linear; }
laplacianSchemes { default Gauss linear limited 0.5; } interpolationSchemes { default linear; } snGradSchemes { default limited 0.5; } wallDist { method meshWave; }""")
    put(case, "system/fvSolution", """solvers {
  p { solver GAMG; smoother GaussSeidel; tolerance 1e-8; relTol 0.05; }
  Phi { $p; relTol 0.01; }
  "(U|k|epsilon)" { solver PBiCGStab; preconditioner DILU; tolerance 1e-9; relTol 0.1; }
  fix { solver GAMG; smoother GaussSeidel; tolerance 1e-11; relTol 1e-6; maxIter 100; }
  c { solver GAMG; smoother GaussSeidel; tolerance 1e-13; relTol 0.02; maxIter 100; } }
SIMPLE { nNonOrthogonalCorrectors 0; consistent yes; residualControl { p 1e-4; U 1e-5; "(k|epsilon)" 1e-5; } }
potentialFlow { nNonOrthogonalCorrectors 4; }
relaxationFactors { equations { U 0.85; k 0.7; epsilon 0.7; } }""")
    put(case, "system/decomposeParDict", f"numberOfSubdomains {RANKS}; method scotch;")
    put(case, "constant/transportProperties", "transportModel Newtonian; nu 1.5e-05;")
    put(case, "constant/turbulenceProperties", f"simulationType RAS; RAS {{ RASModel {turb}; turbulence on; printCoeffs on; {C or ''} }}")


def mesh(name, box, middle, base, zs, boxes=(), stls=(), solids=(), inside=(0, 0, 100)):
    """box, middle: (x0, x1, y0, y1) of the whole air and of the part with buildings. boxes: [(level, min, max)]. stls: [(file, patch, level)]. solids: [(patch, level, min, max)]."""
    case = BUILD / "mesh" / name; shutil.rmtree(case, ignore_errors=True); controls(case); t0 = time.time()
    X, Y = [box[0], middle[0], middle[1], box[1]], [box[2], middle[2], middle[3], box[3]]; v = [(x, y, z) for z in (0, zs[0]) for y in Y for x in X]; at = lambda i, j, k: i + 4 * j + 16 * k
    nx, ny = [[max(1, round((b - a) / base)) for a, b in zip(q, q[1:])] for q in (X, Y)]; blocks = "\n".join(f"hex ({at(i,j,0)} {at(i+1,j,0)} {at(i+1,j+1,0)} {at(i,j+1,0)} {at(i,j,1)} {at(i+1,j,1)} {at(i+1,j+1,1)} {at(i,j+1,1)}) ({nx[i]} {ny[j]} {zs[1]}) simpleGrading (1 1 1)" for j in range(3) for i in range(3))
    face = lambda f: " ".join(f)
    low = lambda i, j: f"({at(i,j,0)} {at(i,j+1,0)} {at(i+1,j+1,0)} {at(i+1,j,0)})"; high = lambda i, j: f"({at(i,j,1)} {at(i+1,j,1)} {at(i+1,j+1,1)} {at(i,j+1,1)})"
    patches = f"""west {{ type patch; faces ({face(f"({at(0,j,0)} {at(0,j,1)} {at(0,j+1,1)} {at(0,j+1,0)})" for j in range(3))}); }} east {{ type patch; faces ({face(f"({at(3,j,0)} {at(3,j+1,0)} {at(3,j+1,1)} {at(3,j,1)})" for j in range(3))}); }}
south {{ type patch; faces ({face(f"({at(i,0,0)} {at(i+1,0,0)} {at(i+1,0,1)} {at(i,0,1)})" for i in range(3))}); }} north {{ type patch; faces ({face(f"({at(i,3,0)} {at(i,3,1)} {at(i+1,3,1)} {at(i+1,3,0)})" for i in range(3))}); }}
top {{ type patch; faces ({face(high(i, j) for i in range(3) for j in range(3))}); }} street {{ type wall; faces ({low(1, 1)}); }} rough {{ type wall; faces ({face(low(i, j) for i in range(3) for j in range(3) if (i, j) != (1, 1))}); }}"""
    put(case, "system/blockMeshDict", f"scale 1; vertices ({' '.join(vec(q) for q in v)}); blocks ({blocks}); edges (); boundary ({patches});")
    geo = "".join(f"{f} {{ type triSurfaceMesh; name {p}; }}\n" for f, p, _ in stls) + "".join(f"{p} {{ type searchableBox; min {vec(a)}; max {vec(b)}; }}\n" for p, _, a, b in solids) + "".join(f"r{i} {{ type searchableBox; min {vec(a)}; max {vec(b)}; }}\n" for i, (_, a, b) in enumerate(boxes))
    surf = "".join(f"{p} {{ level ({l} {l}); patchInfo {{ type wall; }} }}\n" for _, p, l in stls) + "".join(f"{p} {{ level ({l} {l}); patchInfo {{ type wall; }} }}\n" for p, l, *_ in solids)
    put(case, "system/snappyHexMeshDict", f"""castellatedMesh true; snap true; addLayers false; geometry {{ {geo} }}
castellatedMeshControls {{ maxLocalCells 3000000; maxGlobalCells 6000000; minRefinementCells 10; maxLoadUnbalance 0.1; nCellsBetweenLevels 3; features (); refinementSurfaces {{ {surf} }} resolveFeatureAngle 30; refinementRegions {{ {"".join(f"r{i} {{ mode inside; levels ((1e15 {l})); }}" for i, (l, *_) in enumerate(boxes))} }} locationInMesh {vec(inside)}; allowFreeStandingZoneFaces true; }}
snapControls {{ nSmoothPatch 3; tolerance 2.0; nSolveIter 50; nRelaxIter 5; }}
addLayersControls {{ relativeSizes true; layers {{}} expansionRatio 1; finalLayerThickness 0.3; minThickness 0.1; nGrow 0; featureAngle 60; nRelaxIter 3; nSmoothSurfaceNormals 1; nSmoothNormals 3; nSmoothThickness 10; maxFaceThicknessRatio 0.5; maxThicknessToMedialRatio 0.3; minMedialAxisAngle 90; nBufferCellsNoExtrude 0; nLayerIter 10; }}
meshQualityControls {{ maxNonOrtho 65; maxBoundarySkewness 20; maxInternalSkewness 4; maxConcave 80; minVol 1e-13; minTetQuality 1e-15; minArea -1; minTwist 0.02; minDeterminant 0.001; minFaceWeight 0.05; minVolRatio 0.01; minTriangleTwist -1; nSmoothScale 4; errorReduction 0.75; relaxed {{ maxNonOrtho 70; }} }}
mergeTolerance 1e-6; debug 0;""")
    for f, *_ in stls: (case / "constant/triSurface").mkdir(parents=True, exist_ok=True); shutil.copy(BUILD / "stl" / f, case / "constant/triSurface")
    log = sh(case, f"blockMesh > log.block && decomposePar > log.dec && mpirun -np {RANKS} snappyHexMesh -parallel -overwrite > log.snappy 2>&1 && mpirun -np {RANKS} checkMesh -parallel -constant > log.check 2>&1; tail -5 log.snappy; grep -E 'cells:|non-orthogonality|skewness|Mesh OK|Failed|regions' log.check")
    shutil.rmtree(case / "constant/polyMesh"); shutil.rmtree(case / "constant/triSurface", ignore_errors=True); print(name, round(time.time() - t0), "s\n", log, flush=True)


def solve(name, meshed, wind, sources, trees=None, LAD=1., Cd=.2, box_trees=False, U10=4., ref=10., z0=.5, street=.03, wall=.01, Sct=.5, end=600, turb="kEpsilon", C=None, keep=((-130, -70, 0), (90, 70, 40)), clean=True):
    """wind: the angle the wind comes from in the local frame, counterclockwise from +X, in degrees."""
    case = BUILD / "run" / name; t0 = time.time(); m = BUILD / "mesh" / meshed
    if (case / "done.json").exists(): return json.loads((case / "done.json").read_text())
    solved = (case / "log.simple").exists() and "Finalising" in (case / "log.simple").read_text()
    if not solved: shutil.rmtree(case, ignore_errors=True)
    controls(case, end=end, turb=turb, C=C); a = np.radians(wind); d = -np.array([np.cos(a), np.sin(a), 0]).round(9) + 0.
    for i in range(0 if solved else RANKS): shutil.copytree(m / f"processor{i}/constant", case / f"processor{i}/constant")
    us = U10 * KAPPA / np.log((ref + z0) / z0); k = us ** 2 / CMU ** .5; walls = '"(street|rough|walls|ring|bus)"'
    out = dict(east=d[0] > 1e-6, west=d[0] < -1e-6, north=d[1] > 1e-6, south=d[1] < -1e-6); into = dict(east=d[0] < -1e-6, west=d[0] > 1e-6, north=d[1] < -1e-6, south=d[1] > 1e-6)
    abl = f"flowDir {vec(d)}; zDir (0 0 1); Uref {U10}; Zref {ref}; z0 uniform {z0}; d uniform 0; kappa {KAPPA}; Cmu {CMU};"
    def field(n, dims, start, inlet, outlet, wal, extra=""):
        put(case, f"0.orig/{n}", f"dimensions {dims}; internalField uniform {start};\nboundaryField {{ #includeEtc \"caseDicts/setConstraintTypes\"\n" + "".join(f"{s} {{ {inlet if into[s] else outlet if out[s] else 'type zeroGradient;' if n != 'U' else 'type slip;'} }}\n" for s in out) + f"top {{ {extra or 'type zeroGradient;'} }}\n{wal} }}", "volVectorField" if n == "U" else "volScalarField")
    rough = lambda t, more="": f"street {{ type {t}; z0 uniform {street}; kappa {KAPPA}; Cmu {CMU}; {more} value $internalField; }} rough {{ type {t}; z0 uniform {z0}; kappa {KAPPA}; Cmu {CMU}; {more} value $internalField; }} \"(walls|ring|bus)\" {{ type {t}; z0 uniform {wall}; kappa {KAPPA}; Cmu {CMU}; {more} value $internalField; }}"
    H = 100.; field("U", "[0 1 -1 0 0 0 0]", vec(d * U10), f"type atmBoundaryLayerInletVelocity; {abl}", "type inletOutlet; inletValue uniform (0 0 0); value $internalField;", f"{walls} {{ type noSlip; }}", "type slip;")
    field("p", "[0 2 -2 0 0 0 0]", 0, "type zeroGradient;", "type fixedValue; value uniform 0;", f"{walls} {{ type zeroGradient; }}")
    field("k", "[0 2 -2 0 0 0 0]", k, f"type atmBoundaryLayerInletK; {abl}", "type inletOutlet; inletValue $internalField; value $internalField;", f"{walls} {{ type kqRWallFunction; value $internalField; }}")
    field("epsilon", "[0 2 -3 0 0 0 0]", us ** 3 / KAPPA / 12, f"type atmBoundaryLayerInletEpsilon; {abl}", "type inletOutlet; inletValue $internalField; value $internalField;", rough("atmEpsilonWallFunction", "lowReCorrection false;"))
    field("nut", "[0 2 -1 0 0 0 0]", 0, "type calculated; value uniform 0;", "type calculated; value uniform 0;", rough("atmNutkWallFunction"))
    if trees: put(case, "system/canopyDict", f"Cd {Cd}; LAD {LAD}; box {str(box_trees).lower()}; centres ({' '.join(vec(t[0]) for t in trees)}); halves ({' '.join(vec(t[1]) for t in trees)});"); put(case, "constant/fvOptions", "drag { type atmPlantCanopyUSource; selectionMode all; } wake { type atmPlantCanopyTurbSource; selectionMode all; }")
    put(case, "system/exhaustDict", f"Sct {Sct}; loops 60; tolerance 1e-5; keepMin {vec(keep[0])}; keepMax {vec(keep[1])}; sources {{ " + " ".join(f"{n} {{ min {vec(a)}; max {vec(b)}; Sct {(s or [Sct])[0]}; }}" for n, (a, b, *s) in sources.items()) + " }")
    run = f"mpirun --mca mpi_yield_when_idle 1 -np {RANKS}"; [shutil.copytree(case / "0.orig", case / f"processor{i}/0") for i in range(0 if solved else RANKS)]
    sh(case, ("" if solved else f"{run} potentialFoam -parallel > log.potential 2>&1; " + (f"{run} setCanopy -parallel > log.canopy 2>&1 && " if trees else "") + f"{run} simpleFoam -parallel > log.simple 2>&1 && ") + f"{run} exhaustFoam -parallel > log.exhaust 2>&1 && grep c_ log.exhaust")
    n = 8 + len(sources); cells = np.concatenate([np.fromfile(f, "f4").reshape(-1, n) for f in sorted(case.glob("cells*.bin"))]); np.savez(case / "cells.npz", cells=cells, names=list(sources), U10=U10)
    log = (case / "log.simple").read_text(); last = [l for l in log.splitlines() if l.startswith("Time =")][-1]; res = {}
    for l in log.splitlines()[-60:]:
        if "Initial residual" in l: q = l.split("Solving for ")[1]; res[q.split(",")[0]] = float(q.split("Initial residual = ")[1].split(",")[0])
    info = dict(name=name, steps=int(float(last.split("=")[1])), seconds=round(time.time() - t0), residuals=res, exhaust=[l.strip() for l in (case / "log.exhaust").read_text().splitlines() if l.startswith(("c_", "volume"))])
    if clean:
        for p in [*case.glob("processor*"), *case.glob("cells*.bin")]: shutil.rmtree(p) if p.is_dir() else p.unlink()
    (case / "done.json").write_text(json.dumps(info)); print(json.dumps(info), flush=True); return info
