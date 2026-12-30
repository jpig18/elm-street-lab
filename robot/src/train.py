"""Train one policy with PPO from stable-baselines3. Run: python src/train.py <world> <half> <seed> [million steps]
Same network, same settings, same number of steps for every world. Policies go to build/policies/<world>_<half>_<seed>.npz"""
import os, sys, time
os.environ.setdefault("NUMBA_NUM_THREADS", "1"); os.environ.setdefault("OMP_NUM_THREADS", "1")
import numpy as np, torch, gymnasium as gym
from stable_baselines3 import PPO
from stable_baselines3.common.vec_env import VecEnv
import world as W, env as E


class Vec(VecEnv):
    def __init__(self, s): self.s = s; self.ret, self.log = np.zeros(s.n), []; super().__init__(s.n, gym.spaces.Box(-10, 10, (E.OBS,), "f4"), gym.spaces.Box(-1, 1, (2,), "f4"))
    def reset(self): self.s.reset(np.arange(self.s.n)); return self.s.obs.copy()
    def step_async(self, a): self.a = a
    def step_wait(self):
        o, r, d, why = self.s.step(self.a); info = [{}] * self.s.n; r, d = r.copy(), d.copy(); ids = np.flatnonzero(d)
        for e in ids: info[e] = {"terminal_observation": o[e].copy(), "TimeLimit.truncated": False}
        self.log += why[ids].tolist(); self.s.reset(ids); return self.s.obs.copy(), r, d, info
    def close(self): pass
    def get_attr(self, name, indices=None): return [None] * self.num_envs
    def set_attr(self, *a, **k): pass
    def env_method(self, *a, **k): return [None] * self.num_envs
    def env_is_wrapped(self, *a, **k): return [False] * self.num_envs


NAMES = {1: "arrived", 2: "hit", 3: "stuck", 4: "late or lost"}
def rates(log): c = np.bincount(log, minlength=5)[1:]; return {NAMES[i + 1]: round(100 * v / max(c.sum(), 1), 1) for i, v in enumerate(c)}


def train(mode, half, seed, steps=8., quiet=False):
    torch.set_num_threads(int(os.environ["OMP_NUM_THREADS"])); torch.manual_seed(seed); env = Vec(E.Street(mode, half, 512, seed)); t = time.time(); total = steps * 1e6
    model = PPO("MlpPolicy", env, seed=seed, n_steps=64, batch_size=4096, n_epochs=4, learning_rate=lambda left: 7e-4 * left + 5e-5, gamma=.99, gae_lambda=.95, clip_range=.2, ent_coef=.001, max_grad_norm=.5, policy_kwargs=dict(net_arch=[128, 128], activation_fn=torch.nn.Tanh, log_std_init=-.5), device="cpu"); curve = []
    from stable_baselines3.common.callbacks import BaseCallback
    class Log(BaseCallback):
        def _on_step(self): return True
        def _on_rollout_end(self):
            if len(env.log) > 3000 or self.num_timesteps >= total:
                curve.append((self.num_timesteps, *rates(env.log).values())); env.log = []
                if not quiet: print(f"{self.num_timesteps / 1e6:.1f}M {curve[-1][1:]} {time.time() - t:.0f} s", flush=True)
    model.learn(int(total), Log()); p = model.policy; layers = [p.mlp_extractor.policy_net[0], p.mlp_extractor.policy_net[2], p.action_net]
    out = W.ROOT / "build/policies"; out.mkdir(exist_ok=True); np.savez(out / f"{mode}_{half}_{seed}.npz", curve=np.array(curve), **{f"{k}{i}": getattr(l, n).detach().numpy() for i, l in enumerate(layers) for k, n in (("w", "weight"), ("b", "bias"))}); print(mode, half, seed, curve[-1], f"{time.time() - t:.0f} s", flush=True)


if __name__ == "__main__": train(sys.argv[1], sys.argv[2], int(sys.argv[3]), float(sys.argv[4]) if len(sys.argv) > 4 else 8.)
