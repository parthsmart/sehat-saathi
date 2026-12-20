const sharp = require('sharp');
const fs = require('node:fs');
const svg = fs.existsSync('src/app/icon.svg') ? 'src/app/icon.svg' : 'resources/fallback.svg';
async function generate() {
  const mark = await sharp(svg, {density: 600}).resize(1024, 1024).png().toBuffer();
  fs.writeFileSync('resources/icon.png', mark);
  const small = await sharp(mark).resize(640).png().toBuffer();
  await sharp({create: {width: 2732, height: 2732, channels: 4, background: '#F6F9FA'}})
    .composite([{input: small, gravity: 'center'}]).png().toFile('resources/splash.png');
}
generate().catch(error => { console.error(error); process.exitCode = 1; });
