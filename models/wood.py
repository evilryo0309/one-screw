"""The table: pale limed ash, as three long boards that repeat along their length."""
import numpy as np

W, H, BOARDS = 2048, 1056, 3
LENGTH, WIDE = 14.0, 2.4  # metres in the layout's scale


def _field(rng, shape, across, along):
    """Smooth noise that closes on itself, about `along` by `across` pixels to a lump."""
    fy, fx = np.fft.fftfreq(shape[0])[:, None], np.fft.fftfreq(shape[1])[None, :]
    keep = np.exp(-2 * (np.pi * np.pi) * ((fy * across) ** 2 + (fx * along) ** 2) / 4)
    out = np.fft.ifft2(np.fft.fft2(rng.standard_normal(shape)) * keep).real
    return out / out.std()


def _step(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def picture():
    rng = np.random.default_rng(11)
    tall = H // BOARDS
    boards = []
    for i in range(BOARDS):
        shape = (tall, W)
        y = np.linspace(-1, 1, tall)[:, None]
        x = np.linspace(0, 2 * np.pi, W, endpoint=False)[None, :]
        # the saw goes through the rings of the log at a small angle, which draws the long arches
        heart = [0.25, -0.5, 0.1][i] + 0.10 * np.sin(x + i) + 0.04 * np.sin(2 * x + 2 * i)
        depth = 0.75 + 0.55 * np.cos(x + 2.1 * i) + 0.15 * np.cos(2 * x + i)
        r = np.sqrt((y - heart) ** 2 * 1.5 + depth ** 2 * 0.55) + 0.022 * _field(rng, shape, 26, 210)
        year = (r * 15 + 0.12 * _field(rng, shape, 5, 160)) % 1
        late = _step(year, 0.35, 0.92) * (1 - _step(year, 0.94, 1.0))
        fibre = _field(rng, shape, 0.9, 46)
        pores = _step(_field(rng, shape, 0.8, 16), 1.5, 2.3) * (0.35 + 0.65 * late)
        tone = _field(rng, shape, 60, 300)
        light, dark = np.array([0.755, 0.735, 0.695]), np.array([0.705, 0.68, 0.64])
        c = light + (dark - light) * (late * 0.62)[..., None]
        c = c * (1 + 0.012 * fibre + 0.014 * tone)[..., None]
        c = c + (np.array([0.84, 0.83, 0.80]) - c) * (pores * 0.3)[..., None]  # the lime stays in the pores
        c = c * np.array([[1.0, 1.0, 1.0], [0.975, 0.972, 0.965], [1.015, 1.015, 1.02]][i])
        edge = 1 - 0.14 * _step(np.abs(y), 0.978, 1.0)
        boards.append(c * edge[..., None])
    return np.clip(np.concatenate(boards), 0, 1)
