"""The robot, and the MuJoCo model it drives in. Run it to see which curbs the robot can climb: python src/robot.py

A cooler on six driven wheels, the size and weight of today's sidewalk robots: 0.72 x 0.67 m over the wheels, 35 kg, 1.5 m/s.
It turns like a tank, by driving the left and right wheels at different speeds. Lengths in metres, x forward, y left, z up."""
import mujoco, numpy as np

MASS, WHEEL, WIDTH, TOP = 35., .12, .09, 1.5            # kg, wheel radius, wheel width, top speed m/s
AXLES, TRACK = (-.25, 0., .25), .29                     # wheel positions along and across the body, as drawn on the page
TORQUE, FRICTION = 12., .8                              # N m per wheel, rubber on dry concrete
DT, STEP = .2, .005                                     # one decision every 0.2 s, physics every 5 ms
CELL = .05                                              # ground and obstacle squares


def xml(boxes, size, base, extra=""):
    """boxes: (cx, cy, hx, hy) solid obstacles 0.9 m high. size: (hx, hy, rise) of the ground grid, centred on 0, 0."""
    wheels = "".join(f'<body name="w{i}{s}" pos="{x} {y} {WHEEL}"><joint name="s{i}{s}" type="slide" axis="0 0 1" range="-.05 .05" stiffness="3000" damping="150" springref="-.019"/><joint name="j{i}{s}" axis="0 1 0" damping=".05" armature=".01"/>'
                     f'<geom name="g{i}{s}" type="cylinder" size="{WHEEL} {WIDTH / 2}" euler="90 0 0" mass="1" friction="{FRICTION}"/></body>' for i, x in enumerate(AXLES) for s, y in (("l", TRACK), ("r", -TRACK)))
    motors = "".join(f'<velocity joint="j{i}{s}" kv="6" forcerange="-{TORQUE} {TORQUE}"/>' for i in range(3) for s in "lr")
    solid = "".join(f'<geom type="box" pos="{a:.3f} {b:.3f} .45" size="{c:.3f} {d:.3f} .65" contype="2" conaffinity="4" group="3"/>' for a, b, c, d in boxes)
    return f'''<mujoco><option timestep="{STEP}" integrator="implicitfast" cone="elliptic"/><size memory="64M"/>
<asset><hfield name="ground" nrow="{size[4]}" ncol="{size[3]}" size="{size[0]} {size[1]} {size[2]} .1"/></asset>
<worldbody><geom name="ground" type="hfield" hfield="ground" pos="0 0 {base}" contype="1" conaffinity="1" friction="{FRICTION} .01 .001"/>{solid}
<body name="robot" pos="0 0 .02"><freejoint name="root"/><geom name="body" type="box" size=".36 .25 .165" pos="0 0 .405" mass="{MASS - 6}" contype="5" conaffinity="3" friction=".5"/>
<geom name="skirt" type="box" size=".37 .335 .1" pos="0 0 .16" mass="0.001" contype="4" conaffinity="2"/>{wheels}</body>{extra}</worldbody><actuator>{motors}</actuator></mujoco>'''


def build(H, boxes, xc, yc):
    """H: ground height, rows along y (left), columns along x. xc, yc: centre of the grid in the world the boxes are given in."""
    lo, rise = float(H.min()), max(float(np.ptp(H)), .001)
    b = [(a - xc, c - yc, d, e) for a, c, d, e in boxes]
    m = mujoco.MjModel.from_xml_string(xml(b, ((H.shape[1] - 1) * CELL / 2, (H.shape[0] - 1) * CELL / 2, rise, H.shape[1], H.shape[0]), lo))
    m.hfield_data[:] = ((H - lo) / rise).ravel(); return m


TURN = 1.6                                              # skidding wheels turn less than rolling ones would: set by turn_test()
def drive(d, v, w):
    l, r = (v - w * TRACK * TURN) / WHEEL, (v + w * TRACK * TURN) / WHEEL; d.ctrl[:] = (l, r) * 3


def pose(d):
    q = d.qpos[3:7]; yaw = np.arctan2(2 * (q[0] * q[3] + q[1] * q[2]), 1 - 2 * (q[2] ** 2 + q[3] ** 2)); up = 1 - 2 * (q[1] ** 2 + q[2] ** 2)
    return d.qpos[0], d.qpos[1], yaw, up


def step_test(rise, speed=1.0, angle=0., down=False, seconds=6):
    """Drive at a step. Did all of the robot get over it, and how far did it lean?"""
    n = 161; H = np.zeros((n, n)); H[:, n // 2:] = -rise if down else rise; m = build(H, [], 0, 0); d = mujoco.MjData(m); a = np.radians(angle)
    d.qpos[0] = -1.2 * np.cos(a); d.qpos[1] = -1.2 * np.sin(a); d.qpos[3], d.qpos[6] = np.cos(a / 2), np.sin(a / 2); low = 1.
    for i in range(int(seconds / STEP)):
        drive(d, speed, 0); mujoco.mj_step(m, d); low = min(low, pose(d)[3])
        if d.qpos[0] > 1.2: break
    x, y, yaw, up = pose(d); return x > .45, np.degrees(np.arccos(np.clip(low, -1, 1)))


def turn_test():
    H = np.zeros((161, 161)); m = build(H, [], 0, 0); d = mujoco.MjData(m); out = []
    for v, w in ((0, 1.), (0, 2.), (1., .5), (1., 1.5), (1.5, 1.)):
        mujoco.mj_resetData(m, d); yaw = []; pos = []
        for i in range(1000): drive(d, v, w); mujoco.mj_step(m, d); yaw.append(pose(d)[2]); pos.append(d.qpos[:2].copy())
        yaw = np.unwrap(yaw); p = np.array(pos); out.append((v, w, round((yaw[-1] - yaw[400]) / (599 * STEP), 2), round(np.linalg.norm(np.diff(p[400:], axis=0), axis=1).sum() / (599 * STEP), 2)))
    return out


if __name__ == "__main__":
    import time
    t = time.time(); print("asked (v, w), got (w, v):", turn_test(), f"{5000 / (time.time() - t):.0f} steps/s")
    for a in (0, 30, 60):
        for s in (.5, 1., 1.5): print(f"up, {a} degrees off square, {s} m/s:", {round(h, 2): bool(step_test(h, s, a)[0]) for h in np.arange(.02, .21, .02)})
    for a in (0, 45): print(f"down, {a} degrees off square:", {round(h, 2): tuple(int(q) for q in step_test(h, 1., a, True)) for h in np.arange(.06, .21, .02)})
