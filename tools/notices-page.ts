import { marked } from 'marked';

/** The notices as a page of its own, because a phone may offer NOTICES.md as a download. It needs no other file. */
export function noticesPage(markdown: string): string {
  return `<!doctype html>
<html lang="en">
  <head>
    <meta charset="utf-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1" />
    <title>授權 Notices | 一根螺絲 One Screw</title>
    <link rel="icon" href="data:," />
    <style>
      body { max-width: 44rem; margin: 0 auto; padding: 24px 16px 48px; background: #fffaf0; color: #1f2743; font: 16px/1.5 system-ui, "PingFang TC", "Noto Sans TC", "Microsoft JhengHei UI", sans-serif; overflow-wrap: anywhere; -webkit-text-size-adjust: 100%; }
      header { padding-bottom: 12px; border-bottom: 2px solid #1f2743; }
      header p { margin: 0 0 4px; }
      .game { font-size: 20px; font-weight: 700; }
      h1 { font-size: 26px; }
      h2 { margin-top: 36px; font-size: 20px; }
      a { color: #1d4fd0; }
      ul { padding-left: 20px; }
      table { width: 100%; border-collapse: collapse; }
      th, td { padding: 8px 12px 8px 0; border-bottom: 1px solid #1f274333; text-align: left; vertical-align: top; }
      pre { margin: 0; padding: 12px; border-radius: 8px; background: #1f27430d; font: 13px/1.5 system-ui, sans-serif; white-space: pre-wrap; }
      code { font: inherit; }
      @media (max-width: 600px) {
        thead { position: absolute; clip-path: inset(50%); }
        tr { display: block; padding: 10px 0; border-bottom: 1px solid #1f274333; }
        td { display: block; padding: 0; border: 0; }
        td:first-child { font-weight: 600; }
      }
    </style>
  </head>
  <body>
    <header>
      <p class="game"><span lang="zh-Hant">一根螺絲</span> One Screw</p>
      <p lang="zh-Hant">授權：這個遊戲用到別人寫的程式，名單和條款都在下面。條款是英文原文。</p>
      <p>Notices: the code by others in this game, and its licences.</p>
    </header>
    <main>
${marked.parse(markdown, { async: false })}    </main>
  </body>
</html>
`;
}
