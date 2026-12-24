import { writeFileSync } from 'node:fs';
import { layoutText } from './layout-text.ts';
import { plan } from './plan.ts';

writeFileSync(new URL('./layout.json', import.meta.url), layoutText(plan));
