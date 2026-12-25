/** Until the first picture is there, this much of the bar is for the files. The rest is for building the town. */
const FILES = 0.8;

/**
 * Tells what share of the files has arrived, as the look fetches them. It knows a file only once its first bytes are
 * here, so a file that starts late could turn the share back. It waits then.
 */
export function countArrivals(get: typeof fetch, tell: (share: number) => void): typeof fetch {
  let [wanted, here, told] = [0, 0, 0];
  const count = async (copy: ReadableStream<Uint8Array>): Promise<void> => {
    for (const reader = copy.getReader(); ; ) {
      const { done, value } = await reader.read();
      if (done) return;
      here += value.length;
      if (here / wanted <= told) continue;
      told = here / wanted;
      tell(told);
    }
  };
  return async (...what) => {
    const response = await get(...what);
    const size = Number(response.headers.get('content-length'));
    // The size of a packed file is not that of the bytes that come out of it.
    if (!size || response.headers.has('content-encoding')) return response;
    wanted += size;
    // The look itself hears of a file that breaks off.
    const copy = response.clone().body;
    if (copy) count(copy).catch(() => {});
    return response;
  };
}

/** Fills the bar while something opens. */
export async function fillWhile<T>(bar: HTMLProgressElement, opening: () => Promise<T>): Promise<T> {
  const { fetch } = window;
  window.fetch = countArrivals(fetch.bind(window), (share) => {
    bar.value = share * FILES;
  });
  try {
    return await opening();
  } finally {
    window.fetch = fetch;
  }
}
