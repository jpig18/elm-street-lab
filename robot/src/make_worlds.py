"""Build every practice world: 32 random layouts of each kind, for each half. Run: python src/make_worlds.py [processes]"""
import sys
from multiprocessing import Pool
import world as W
if __name__ == "__main__":
    with Pool(int(sys.argv[1]) if len(sys.argv) > 1 else 4) as p: p.starmap(W.make, [(m, h, k) for m in ("street", "boxes", "boxes+curbs", "curbs", "objects") for h in W.HALVES for k in range(32)], chunksize=4)
    W.make("empty", "west", 0); W.make("empty", "east", 0)
