import { cp, mkdir, writeFile } from 'node:fs/promises';

const origin = (process.env.HF_SPACE_URL || '').trim().replace(/\/$/, '');
if (!/^https:\/\/[a-z0-9-]+\.hf\.space$/.test(origin)) {
  throw new Error('Set HF_SPACE_URL to the public https://…hf.space origin for LinguaSwitch.');
}

const output = '.vercel/output';
await mkdir(output, { recursive: true });
await cp('public', output + '/static', { recursive: true });
await writeFile(output + '/config.json', JSON.stringify({
  version: 3,
  routes: [
    { src: '^/translate$', methods: ['POST'], dest: origin + '/translate' },
    { handle: 'filesystem' },
    { src: '^/$', dest: '/index.html' }
  ]
}, null, 2));
