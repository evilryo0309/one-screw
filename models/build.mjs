// Rebuilds every model from its scripts: prints the sheets, bakes in Blender, packs for the page.
// node models/build.mjs [ground|fixed|moving|table ...]   BLENDER points to the program when it is not on the path.
import { spawnSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';

const at = (path) => fileURLToPath(new URL(path, import.meta.url));
const blender = process.env.BLENDER ?? 'blender';
const groups = process.argv.slice(2);

function run(program, args) {
  const { status, error, stdout, stderr } = spawnSync(program, args, { encoding: 'utf8', windowsHide: true });
  const said = `${stdout ?? ''}${stderr ?? ''}`;
  if (error || status !== 0 || /^Traceback/m.test(said)) {
    console.error(said);
    throw error ?? new Error(`${program} ${args.join(' ')} failed`);
  }
  return said;
}

console.log(run(process.execPath, [at('print/draw.mjs')]).trim());
for (const group of groups.length ? groups : ['ground', 'fixed', 'moving', 'table']) {
  const said = run(blender, [
    '--background',
    '--factory-startup',
    '--python-exit-code',
    '1',
    '--python',
    at('bake.py'),
    '--',
    group,
  ]);
  console.log(
    said
      .split(/\r?\n/)
      .filter((line) => line.startsWith(`[${group}`))
      .join('\n'),
  );
}
console.log(run(process.execPath, [at('pack.mjs')]).trim());
