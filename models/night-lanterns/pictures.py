"""Reads what Cycles wrote and writes the small pictures that the page loads."""
import numpy as np
import OpenImageIO as oiio

def read(path):
    """Every pass of a layered picture, rows from the top."""
    source = oiio.ImageInput.open(str(path))
    passes = {}
    while source.seek_subimage(len(passes), 0):
        spec = source.spec()
        name = spec.channelnames[0].split(".")[-2]
        n = min(spec.nchannels, 3)
        values = source.read_image(len(passes), 0, 0, n, "float")
        passes[name] = np.nan_to_num(values.reshape(spec.height, spec.width, n))
    source.close()
    return passes


def coded(light, how):
    """Any brightness in one byte, with most of its steps in the dark. night.glsl turns it back."""
    light = np.maximum(light, 0)
    return (light / (light + how["half"])) ** (1 / how["gamma"])


def write(path, values):
    """Values from 0 to 1, as they are."""
    h, w, n = values.shape
    out = oiio.ImageOutput.create(str(path))
    spec = oiio.ImageSpec(w, h, n, "uint8")
    # without this the writer divides every colour by alpha
    spec.attribute("oiio:UnassociatedAlpha", 1)
    out.open(str(path), spec)
    out.write_image(np.round(np.clip(values, 0, 1) * 255).astype(np.uint8))
    out.close()
